"""
Modbus RTU Sniffer 主模組
"""

import threading
import time
import json
import os
from typing import Optional, Callable, List
from dataclasses import dataclass, field
from datetime import datetime

try:
    import serial
except ImportError:
    print("請安裝 pyserial: pip install pyserial")
    serial = None

from .modbus.rtu_parser import ModbusRTUParser
from .gui.serial_config import SerialConfig

@dataclass
class SnifferPacket:
    """Sniffer 封包資料"""
    timestamp: str
    direction: str  # "TX" (Master to Slave) or "RX" (Slave to Master)
    slave_address: int
    function_code: int
    function_name: str
    data: str  # Hex string
    decoded: str
    raw: bytes
    valid: bool
    error: str = ""
    
    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "direction": self.direction,
            "slave_address": self.slave_address,
            "function_code": self.function_code,
            "function_name": self.function_name,
            "data": self.data,
            "decoded": self.decoded,
            "valid": self.valid,
            "error": self.error
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


class ModbusRTUSniffer:
    """Modbus RTU 封包監聽器"""
    
    def __init__(self, 
                 port: str = "COM1",
                 baudrate: int = 9600,
                 bytesize: int = 8,
                 parity: str = "N",
                 stopbits: float = 1,
                 timeout: float = 1.0):
        self.port = port
        self.baudrate = baudrate
        self.bytesize = bytesize
        self.parity = parity
        self.stopbits = stopbits
        self.timeout = timeout
        
        self.parser = ModbusRTUParser()
        self.config = SerialConfig()
        
        self.running = False
        self.thread: Optional[threading.Thread] = None
        self.packets: List[SnifferPacket] = []
        self.lock = threading.Lock()
        
        # 回調函數
        self.on_packet_callback: Optional[Callable[[SnifferPacket], None]] = None
        
        # 串列連線
        self.serial_conn: Optional[serial.Serial] = None
    
    def start(self):
        """啟動監聽"""
        if not self.config:
            self.config = SerialConfig()
        
        if serial is None:
            raise ImportError("請安裝 pyserial: pip install pyserial")
        
        self.running = True
        self.thread = threading.Thread(target=self._read_loop, daemon=True)
        self.thread.start()
    
    def stop(self):
        """停止監聽"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
    
    def open_serial(self) -> bool:
        """開啟串列連線"""
        try:
            if self.serial_conn and self.serial_conn.is_open:
                self.serial_conn.close()
            
            self.serial_conn = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                bytesize=self.bytesize,
                parity=self.parity,
                stopbits=self.stopbits,
                timeout=self.timeout
            )
            return True
        except Exception as e:
            print(f"開啟串列連線失敗: {e}")
            return False
    
    def _read_loop(self):
        """讀取迴圈"""
        if not self.open_serial():
            return
        
        buffer = b""
        last_activity = time.time()
        packet_start = 0
        
        while self.running:
            if not self.serial_conn or not self.serial_conn.is_open:
                break
            
            # 讀取資料
            if self.serial_conn.in_waiting:
                data = self.serial_conn.read(self.serial_conn.in_waiting)
                buffer += data
                last_activity = time.time()
                
                # 檢查是否完成一個封包
                while len(buffer) >= 4:
                    # 嘗試找出完整的 Modbus RTU 封包
                    if self._is_valid_packet(buffer):
                        packet = buffer[:packet_start + 1] if packet_start > 0 else buffer[:4]
                        
                        # 解析封包
                        result = self.parser.parse(packet)
                        
                        # 建立 SnifferPacket
                        sl = result.get("slave_address", 0)
                        fc = result.get("function_code", 0)
                        fn = result.get("function_name", "未知")
                        dec = result.get("decoded", "")
                        err = result.get("error", "")
                        
                        sp = SnifferPacket(
                            timestamp=datetime.now().strftime("%H:%M:%S.%f")[:-3],
                            direction="RX",
                            slave_address=sl,
                            function_code=fc,
                            function_name=fn,
                            data=packet.hex().upper(),
                            decoded=dec,
                            raw=packet,
                            valid=result.get("valid", False),
                            error=err
                        )
                        
                        with self.lock:
                            self.packets.append(sp)
                        
                        # 呼叫回調
                        if self.on_packet_callback:
                            self.on_packet_callback(sp)
                        
                        # 移除已處理的資料
                        buffer = buffer[packet_start + 1:] if packet_start > 0 else buffer[4:]
                        packet_start = 0
                    else:
                        packet_start += 1
                        if packet_start >= len(buffer) - 3:
                            break
            
            # 超時處理
            if time.time() - last_activity > self.timeout:
                if buffer and len(buffer) > 0:
                    # 重置緩衝區
                    buffer = b""
                last_activity = time.time()
            
            time.sleep(0.001)  # 避免 CPU 使用率過高
    
    def _is_valid_packet(self, data: bytes) -> bool:
        """檢查資料是否是有效的 Modbus RTU 封包"""
        if len(data) < 4:
            return False
        
        # 檢查 CRC
        from .modbus.crc import check_crc
        return check_crc(data)
    
    def get_packets(self) -> List[SnifferPacket]:
        """取得所有封包"""
        with self.lock:
            return list(self.packets)
    
    def clear_packets(self):
        """清除所有封包"""
        with self.lock:
            self.packets.clear()
    
    def set_port(self, port: str):
        self.port = port
    
    def set_baudrate(self, baudrate: int):
        self.baudrate = baudrate
    
    def set_parity(self, parity: str):
        self.parity = parity
    
    def set_stopbits(self, stopbits: float):
        self.stopbits = stopbits
    
    def set_timeout(self, timeout: float):
        self.timeout = timeout


# 便利函數：列出可用的串列埠
def list_serial_ports() -> List[str]:
    """列出系統上所有可用的串列埠"""
    if serial is None:
        return []
    
    try:
        from serial.tools import list_ports
        return [port.device for port in list_ports.comports()]
    except Exception:
        return []