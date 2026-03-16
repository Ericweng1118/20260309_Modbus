"""
Modbus RTU Sniffer GUI 主視窗
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import time
from datetime import datetime
import json
import os
import queue

from .serial_config import SerialConfig
from ..modbus.rtu_parser import ModbusRTUParser
from ..sniffer import ModbusRTUSniffer, SnifferPacket, list_serial_ports


class ModbusSnifferGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Modbus RTU Sniffer")
        self.root.geometry("1400x900")
        
        self.sniffer = None
        self.running = False
        self.packet_queue = queue.Queue()
        self.packets = []
        self.config = SerialConfig()
        
        # 取得目前設定
        self.com_port = self.config.get_port()
        self.baudrate = self.config.get_baudrate()
        self.parity = self.config.get_parity()
        self.stopbits = self.config.get_stopbits()
        
        self.setup_ui()
        self.populate_serial_ports()
        self.update_info("Modbus RTU Sniffer 已就緒，請設定串列通訊參數後開始監聽。")
    
    def setup_ui(self):
        # 主容器
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # 標題
        title_label = ttk.Label(main_frame, text="Modbus RTU Sniffer - Modbus RTU 封包監聽器", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=4, pady=(0, 10))
        
        # 設定區域
        config_frame = ttk.LabelFrame(main_frame, text="串列通訊設定", padding="10")
        config_frame.grid(row=1, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 10))
        config_frame.columnconfigure(1, weight=1)
        
        # COM Port
        ttk.Label(config_frame, text="COM Port:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.com_port_var = tk.StringVar(value=self.com_port)
        self.com_port_combo = ttk.Combobox(config_frame, textvariable=self.com_port_var, 
                                          width=20, state="readonly")
        self.com_port_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        
        # 波特率
        ttk.Label(config_frame, text="Baud Rate:").grid(row=0, column=2, sticky=tk.W, padx=5)
        self.baudrate_var = tk.StringVar(value=str(self.baudrate))
        baud_rates = ["9600", "19200", "38400", "57600", "115200"]
        self.baudrate_combo = ttk.Combobox(config_frame, textvariable=self.baudrate_var, 
                                          values=baud_rates, width=15, state="readonly")
        self.baudrate_combo.grid(row=0, column=3, sticky=tk.W, padx=5)
        
        # 停止位元
        ttk.Label(config_frame, text="Stop Bits:").grid(row=1, column=0, sticky=tk.W, padx=5)
        self.stopbits_var = tk.StringVar(value=str(self.stopbits))
        stop_bits = ["1", "1.5", "2"]
        self.stopbits_combo = ttk.Combobox(config_frame, textvariable=self.stopbits_var, 
                                          values=stop_bits, width=15, state="readonly")
        self.stopbits_combo.grid(row=1, column=1, sticky=tk.W, padx=5, pady=2)
        
        # 狀態區域
        status_frame = ttk.Frame(main_frame)
        status_frame.grid(row=2, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.status_var = tk.StringVar(value="就緒")
        status_label = ttk.Label(status_frame, textvariable=self.status_var, 
                                foreground="blue", font=("Arial", 10))
        status_label.pack(side=tk.LEFT)
        
        # 捕獲數量
        self.packet_count_var = tk.StringVar(value="已捕獲: 0")
        packet_count_label = ttk.Label(status_frame, textvariable=self.packet_count_var,
                                      font=("Arial", 10, "bold"))
        packet_count_label.pack(side=tk.RIGHT)
        
        # 資訊區域
        info_frame = ttk.LabelFrame(main_frame, text="功能碼資訊", padding="10")
        info_frame.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.info_text = scrolledtext.ScrolledText(info_frame, height=8, state="disabled",
                                                  wrap=tk.WORD)
        self.info_text.pack(fill=tk.BOTH, expand=True)
        
        # 表格區域
        table_frame = ttk.LabelFrame(main_frame, text="捕獲的 Modbus 封包", padding="5")
        table_frame.grid(row=4, column=0, columnspan=4, 
                        sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)
        
        # 欄位設定
        columns = ("時間", "來源", "目標", "功能碼", "資料", "狀態", "解碼")
        self.tree = ttk.Treeview(table_frame, columns=columns, 
                                show="tree headings", height=20)
        self.tree.column("#0", width=0, stretch=tk.NO)
        self.tree.heading("時間", text="時間")
        self.tree.column("時間", width=120)
        self.tree.heading("來源", text="來源")
        self.tree.column("來源", width=60)
        self.tree.heading("目標", text="目標")
        self.tree.column("目標", width=50)
        self.tree.heading("功能碼", text="功能碼")
        self.tree.column("功能碼", width=70)
        self.tree.heading("資料", text="資料")
        self.tree.column("資料", width=150)
        self.tree.heading("狀態", text="狀態")
        self.tree.column("狀態", width=60)
        self.tree.heading("解碼", text="解碼")
        self.tree.column("解碼", width=200)
        
        # 滾動條
        scrollbar_y = ttk.Scrollbar(table_frame, orient="vertical", 
                                   command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(table_frame, orient="horizontal", 
                                   command=self.tree.xview)
        self.tree.configure(yscroll=scrollbar_y.set, xscroll=scrollbar_x.set)
        
        # 布局
        self.tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar_y.grid(row=0, column=1, sticky=(tk.N, tk.S))
        scrollbar_x.grid(row=1, column=0, sticky=(tk.W, tk.E))
        
        # 按鈕區域
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=5, column=0, columnspan=4, pady=(0, 10))
        
        self.start_button = ttk.Button(button_frame, text="開始監聽", 
                                      command=self.start_sniffing)
        self.start_button.pack(side=tk.LEFT, padx=5)
        
        self.stop_button = ttk.Button(button_frame, text="停止監聽", 
                                     command=self.stop_sniffing, 
                                     state="disabled")
        self.stop_button.pack(side=tk.LEFT, padx=5)
        
        self.clear_button = ttk.Button(button_frame, text="清除資料", 
                                      command=self.clear_data)
        self.clear_button.pack(side=tk.LEFT, padx=5)
        
        self.refresh_button = ttk.Button(button_frame, text="重新整理串列埠", 
                                        command=self.populate_serial_ports)
        self.refresh_button.pack(side=tk.LEFT, padx=5)
        
        # 設定調整行為
        main_frame.rowconfigure(4, weight=1)
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)
        
    def populate_serial_ports(self):
        """更新串列埠列表"""
        try:
            ports = list_serial_ports()
            self.com_port_combo['values'] = ports
            if ports:
                # 嘗試從設定中恢復上次使用的串列埠
                if self.com_port in ports:
                    self.com_port_combo.set(self.com_port)
                else:
                    self.com_port_combo.current(0)
        except Exception as e:
            self.update_status(f"錯誤: {e}", "red")
    
    def start_sniffing(self):
        """開始監聽"""
        # 更新設定
        self.com_port = self.com_port_var.get()
        self.baudrate = int(self.baudrate_var.get())
        self.stopbits = float(self.stopbits_var.get())
        
        # 儲存設定
        self.config.set_port(self.com_port)
        self.config.set_baudrate(self.baudrate)
        self.config.set_stopbits(self.stopbits)
        
        # 檢查串列埠
        if not self.com_port:
            messagebox.showwarning("警告", "請選擇一個有效的串列埠")
            return
        
        try:
            # 建立 sniffer
            self.sniffer = ModbusRTUSniffer(
                port=self.com_port,
                baudrate=self.baudrate,
                bytesize=8,
                parity="N",
                stopbits=self.stopbits,
                timeout=1.0
            )
            
            # 設定回調
            self.sniffer.on_packet_callback = self.on_packet
            
            # 啟動 sniffer
            self.sniffer.start()
            
            self.running = True
            self.update_status("正在監聽...", "green")
            self.start_button.config(state="disabled")
            self.stop_button.config(state="normal")
            
            # 開始處理封包佇列
            self.root.after(100, self.process_packets)
            
        except Exception as e:
            self.update_status(f"啟動失敗: {e}", "red")
            messagebox.showerror("錯誤", f"無法開啟串列埠: {e}")
    
    def stop_sniffing(self):
        """停止監聽"""
        self.running = False
        if self.sniffer:
            self.sniffer.stop()
            self.sniffer = None
        self.update_status("監聽已停止", "blue")
        self.start_button.config(state="normal")
        self.stop_button.config(state="disabled")
    
    def clear_data(self):
        """清除資料"""
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.packets.clear()
        self.packet_count_var.set("已捕獲: 0")
        self.update_info("資料已清除，請重新監聽。")
    
    def on_packet(self, packet: SnifferPacket):
        """封包回調"""
        self.packet_queue.put(packet)
    
    def process_packets(self):
        """處理封包佇列"""
        if not self.running:
            return
        
        try:
            while True:
                packet = self.packet_queue.get_nowait()
                self.add_packet_to_tree(packet)
        except queue.Empty:
            pass
        
        if self.running:
            self.root.after(100, self.process_packets)
    
    def add_packet_to_tree(self, packet: SnifferPacket):
        """將封包加入樹狀視圖"""
        # 決定來源/目標
        source = "Slave" if packet.direction == "RX" else "Master"
        target = "Master" if packet.direction == "RX" else "Slave"
        
        # 決定狀態
        status = "OK" if packet.valid else "ERROR"
        status_color = "green" if packet.valid else "red"
        
        # 建立樹狀項目
        item_id = self.tree.insert("", "end", 
                                  values=(
                                      packet.timestamp,
                                      source,
                                      f"#{packet.slave_address}",
                                      f"{packet.function_code} ({packet.function_name})",
                                      packet.data,
                                      status,
                                      packet.decoded
                                  ))
        
        # 設定項目顏色
        if not packet.valid:
            self.tree.item(item_id, tags=("error",))
        self.tree.tag_configure("error", foreground="red")
        
        # 更新封包計數
        count = len(self.packets) + 1
        self.packet_count_var.set(f"已捕獲: {count}")
        
        # 更新封包列表
        self.packets.append(packet)
        
        # 更新資訊區域
        self.update_info(self.get_packet_info(packet))
    
    def get_packet_info(self, packet: SnifferPacket) -> str:
        """取得封包資訊"""
        lines = [
            f"時間: {packet.timestamp}",
            f"方向: {packet.direction}",
            f"從機位址: {packet.slave_address}",
            f"功能碼: {packet.function_code} ({packet.function_name})",
            f"資料: {packet.data}",
            f"解碼: {packet.decoded}",
        ]
        if not packet.valid:
            lines.append(f"錯誤: {packet.error}")
        return "\n".join(lines)
    
    def update_info(self, text: str):
        """更新資訊區域"""
        self.info_text.config(state="normal")
        self.info_text.insert("end", text + "\n")
        self.info_text.see("end")
        self.info_text.config(state="disabled")
    
    def update_status(self, text: str, color: str = "blue"):
        """更新狀態區域"""
        self.status_var.set(text)
        self.status_var._default_color = color


def main():
    root = tk.Tk()
    app = ModbusSnifferGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()