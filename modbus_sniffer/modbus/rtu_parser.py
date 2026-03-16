"""
Modbus RTU 解析器模組
"""

from .crc import calculate_crc, check_crc

# Modbus 功能碼定義
FUNCTION_CODES = {
    0x01: "讀取線圈",
    0x02: "讀取離散輸入",
    0x03: "讀取保持寄存器",
    0x04: "讀取輸入寄存器",
    0x05: "寫入單個線圈",
    0x06: "寫入單個寄存器",
    0x07: "讀取異常狀態",
    0x08: "診斷",
    0x0B: "讀取消息緩衝區",
    0x0C: "讀取事件計數",
    0x0D: "讀取通訊事件記錄",
    0x0E: "讀取 PID 參數",
    0x0F: "寫入多個線圈",
    0x10: "寫入多個寄存器",
    0x11: "報告故障",
    0x14: "讀寫多個寄存器",
    0x17: "寫入并讀取寄存器",
    0x55: "ASCII 模式",
    0x81: "異常",
}

# 簡單的資料解碼
def decode_register_data(data: bytes) -> str:
    """解碼寄存器資料"""
    if len(data) < 2:
        return "無資料"
    
    result = []
    # 以 16 位元為單位解碼
    for i in range(0, len(data), 2):
        if i + 1 < len(data):
            value = (data[i] << 8) | data[i + 1]
            result.append(f"0x{value:04X} ({value})")
    return ", ".join(result)

def decode_coil_data(data: bytes, coil_count: int) -> str:
    """解碼線圈資料"""
    result = []
    for byte_idx, byte in enumerate(data):
        for bit_idx in range(8):
            coil_num = byte_idx * 8 + bit_idx
            if coil_num >= coil_count:
                break
            coil_state = (byte >> bit_idx) & 1
            result.append(f" coils[{coil_num}]={coil_state}")
    return ", ".join(result) if result else "無資料"

class ModbusRTUParser:
    def __init__(self):
        self.packets = []
    
    def parse(self, data: bytes, timestamp: str = None) -> dict:
        """
        解析 Modbus RTU 資料
        :param data: 要解析的資料
        :param timestamp: 時間戳記
        :return: 解析結果字典
        """
        if len(data) < 4:
            return {
                "valid": False,
                "error": "資料太短",
                "raw": data.hex()
            }
        
        if not check_crc(data):
            return {
                "valid": False,
                "error": "CRC 錯誤",
                "raw": data.hex()
            }
        
        # 解析報文
        slave_address = data[0]
        function_code = data[1]
        function_name = FUNCTION_CODES.get(function_code, f"未知功能碼 (0x{function_code:02X})")
        
        result = {
            "valid": True,
            "timestamp": timestamp or "",
            "slave_address": slave_address,
            "function_code": function_code,
            "function_name": function_name,
            "raw": data.hex(),
            "decoded": ""
        }
        
        try:
            # 根據功能碼解析資料
            if function_code == 0x01 or function_code == 0x02:
                # 讀取線圈/離散輸入
                byte_count = data[2]
                coil_data = data[3:-2]
                result["decoded"] = f"位元組數: {byte_count}, {decode_coil_data(coil_data, byte_count * 8)}"
            
            elif function_code == 0x03 or function_code == 0x04:
                # 讀取寄存器
                byte_count = data[2]
                register_data = data[3:-2]
                result["decoded"] = f"位元組數: {byte_count}, {decode_register_data(register_data)}"
            
            elif function_code == 0x05:
                # 寫入單個線圈
                register_address = (data[2] << 8) | data[3]
                value = (data[4] << 8) | data[5]
                result["decoded"] = f"位址: {register_address}, 值: {value}"
            
            elif function_code == 0x06:
                # 寫入單個寄存器
                register_address = (data[2] << 8) | data[3]
                value = (data[4] << 8) | data[5]
                result["decoded"] = f"位址: {register_address}, 值: {value}"
            
            elif function_code == 0x0F:
                # 寫入多個線圈
                start_address = (data[2] << 8) | data[3]
                coil_count = (data[4] << 8) | data[5]
                result["decoded"] = f"起始位址: {start_address}, 數量: {coil_count}"
            
            elif function_code == 0x10:
                # 寫入多個寄存器
                start_address = (data[2] << 8) | data[3]
                register_count = (data[4] << 8) | data[5]
                result["decoded"] = f"起始位址: {start_address}, 數量: {register_count}"
            
            else:
                # 其他功能碼，顯示原始資料
                result["decoded"] = f"原始資料: {data[2:-2].hex()}"
        
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    def parse_request(self, data: bytes) -> dict:
        """解析請求報文"""
        return self.parse(data)
    
    def parse_response(self, data: bytes) -> dict:
        """解析回應報文"""
        return self.parse(data)
    
    def parse_error(self, data: bytes) -> dict:
        """解析錯誤報文"""
        if len(data) < 3:
            return {"valid": False, "error": "資料太短"}
        
        slave_address = data[0]
        function_code = data[1] | 0x80  # 錯誤報文的功能碼會設定最高位
        exception_code = data[2]
        
        exception_messages = {
            0x01: "不支援的功能碼",
            0x02: "資料位址無效",
            0x03: "資料值無效",
            0x04: "設備故障",
            0x05: "確認",
            0x06: "設備busy",
            0x07: "Negativeacknowledge",
            0x08: "記憶體奇偶錯誤",
            0x09: "gateway路徑無效",
            0x0A: "gateway目標無效",
        }
        
        return {
            "valid": True,
            "error": exception_messages.get(exception_code, f"未知錯誤 (0x{exception_code:02X})"),
            "slave_address": slave_address,
            "function_code": function_code,
            "exception_code": exception_code
        }