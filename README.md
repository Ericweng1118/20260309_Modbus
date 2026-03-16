# Modbus RTU Sniffer

一個 Python 編寫的 Modbus RTU 封包監聽器，具有圖形介面，類似 Wireshark。

## 功能特點

- ✅ 透過 USB 轉 RS485 串流裝置監聽 Modbus RTU 封包
- ✅ 圖形介面顯示，類似 Wireshark 的封包列表
- ✅ 自動解析 Modbus 功能碼和資料
- ✅ 支援多種波特率 (9600, 19200, 38400, 57600, 115200)
- ✅ 自動儲存設定

## 系統需求

- Windows 11 (已測試)
- Python 3.7 或更高版本
- USB 轉 RS485 串流裝置

## 安裝步驟

1. 確認已安裝 Python 3.7+

2. 下載專案到本地

3. 開啟命令提示字元，執行：
   ```cmd
   pip install pyserial
   ```

4. 運行程式：
   ```cmd
   python main.py
   ```

## 使用說明

1. **選擇串列埠**
   - 從下拉選單選擇 USB 轉 RS485 裝置對應的 COM Port
   - 可按「重新整理串列埠」按鈕更新列表

2. **設定串列參數**
   - 波特率 (Baud Rate): 預設 9600
   - 停止位元 (Stop Bits): 預設 1

3. **開始監聽**
   - 點擊「開始監聽」按鈕
   - 程式會顯示捕獲的 Modbus 封包

4. **監聽畫面**
   - **時間**: 封包捕獲時間
   - **來源**: Master (主機) 或 Slave (從機)
   - **目標**: 對端設備
   - **功能碼**: Modbus 功能碼 (如 01, 03, 06 等)
   - **資料**: 原始資料
   - **狀態**: OK (正確) 或 ERROR (錯誤)
   - **解碼**: 自動解析的資料

5. **其他功能**
   - **停止監聽**: 點擊停止按鈕
   - **清除資料**: 清空目前的封包列表
   - **重新整理串列埠**: 更新串列埠列表

## Modbus 功能碼說明

| 功能碼 | 名稱 | 說明 |
|--------|------|------|
| 01 | Read Coils | 讀取線圈狀態 |
| 02 | Read Discrete Inputs | 讀取輸入狀態 |
| 03 | Read Holding Registers | 讀取保持寄存器 |
| 04 | Read Input Registers | 讀取輸入寄存器 |
| 05 | Write Single Coil | 寫入單個線圈 |
| 06 | Write Single Register | 寫入單個寄存器 |
| 15 | Write Multiple Coils | 寫入多個線圈 |
| 16 | Write Multiple Registers | 寫入多個寄存器 |
| 22 | Mask Write Register | 掩码写入寄存器 |
| 23 | Read/Write Registers | 讀寫寄存器 |

## 注意事項

1. 確保 USB 轉 RS485 裝置已正確連接
2. 確保 Modbus 線路已正確連接
3. 波特率必須與被監聽設備的設定一致
4. 本程式僅能監聽，不能發送 Modbus 請求

## 技術細節

- GUI 框架: Tkinter
- 串列通訊: pyserial
- 封包解析: Modbus RTU 協議解析

## 常見問題

**Q: 找不到串列埠？**
A: 請檢查 USB 轉 RS485 裝置是否正確連接，並安裝驅動程式。

**Q: 無法捕獲資料？**
A: 請檢查波特率設定是否正確，以及 Modbus 線路是否連接正常。

**Q: 錯誤: 無法開啟串列埠？**
A: 請確認該串列埠未被其他程式使用。

## 更新日誌

### v1.0.0
- 初始版本
- 支援基本 Modbus RTU 封包監聽
- 支援常见功能碼解析
- 圖形介面顯示