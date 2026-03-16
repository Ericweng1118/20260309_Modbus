"""
CRC 計算模組 - Modbus RTU CRC16 計算
"""

def calculate_crc(data: bytes) -> int:
    """
    計算 Modbus RTU CRC16
    :param data: 要計算的資料
    :return: CRC16 值
    """
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc

def check_crc(data: bytes) -> bool:
    """
    檢查資料的 CRC 是否正確
    :param data: 包含 CRC 的完整資料
    :return: CRC 是否正確
    """
    if len(data) < 2:
        return False
    calculated_crc = calculate_crc(data[:-2])
    received_crc = (data[-1] << 8) | data[-2]
    return calculated_crc == received_crc

def get_crc(data: bytes) -> bytes:
    """
    獲取資料的 CRC（以位元組形式返回）
    :param data: 要計算的資料
    :return: CRC 的位元組表示
    """
    crc = calculate_crc(data)
    return bytes([crc & 0xFF, (crc >> 8) & 0xFF])