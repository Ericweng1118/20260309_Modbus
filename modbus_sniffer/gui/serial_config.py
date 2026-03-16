"""
串列通訊設定模組
"""

import json
import os
from typing import Optional

# 預設設定
DEFAULT_SETTINGS = {
    "port": "COM1",
    "baudrate": 9600,
    "bytesize": 8,
    "parity": "N",
    "stopbits": 1,
    "timeout": 1.0,
    "flow_control": False
}

class SerialConfig:
    def __init__(self, config_file: str = None):
        self.config_file = config_file or os.path.join(
            os.path.dirname(os.path.dirname(__file__)), 
            "config", 
            "settings.json"
        )
        self.settings = self.load_settings()
    
    def load_settings(self) -> dict:
        """從設定檔案載入設定"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass
        return DEFAULT_SETTINGS.copy()
    
    def save_settings(self):
        """儲存設定到檔案"""
        try:
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"儲存設定失敗: {e}")
    
    def get_port(self) -> str:
        return self.settings.get("port", DEFAULT_SETTINGS["port"])
    
    def set_port(self, port: str):
        self.settings["port"] = port
        self.save_settings()
    
    def get_baudrate(self) -> int:
        return self.settings.get("baudrate", DEFAULT_SETTINGS["baudrate"])
    
    def set_baudrate(self, baudrate: int):
        self.settings["baudrate"] = baudrate
        self.save_settings()
    
    def get_bytesize(self) -> int:
        return self.settings.get("bytesize", DEFAULT_SETTINGS["bytesize"])
    
    def set_bytesize(self, bytesize: int):
        self.settings["bytesize"] = bytesize
        self.save_settings()
    
    def get_parity(self) -> str:
        return self.settings.get("parity", DEFAULT_SETTINGS["parity"])
    
    def set_parity(self, parity: str):
        self.settings["parity"] = parity
        self.save_settings()
    
    def get_stopbits(self) -> float:
        return self.settings.get("stopbits", DEFAULT_SETTINGS["stopbits"])
    
    def set_stopbits(self, stopbits: float):
        self.settings["stopbits"] = stopbits
        self.save_settings()
    
    def get_timeout(self) -> float:
        return self.settings.get("timeout", DEFAULT_SETTINGS["timeout"])
    
    def set_timeout(self, timeout: float):
        self.settings["timeout"] = timeout
        self.save_settings()