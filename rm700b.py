import subprocess
import os
import sys
import vgamepad as vg

# ==================== 配置區域 ====================
JOYSTICK_EVENT = "event7"  # 搖桿、波輪、五維鍵 (ABS)
BUTTON_EVENT = "event6"    # 物理 GPIO 按鍵 (KEY)
# ==================================================

# 初始化虛擬手把 (ViGEmBus)
try:
    gamepad = vg.VX360Gamepad()
    print(f"\u001b[32;1m[成功] 虛擬手把已載入！")
    print(f"[解鎖完全體] 搖桿/波輪/五維鍵({JOYSTICK_EVENT}) + 實體功能鍵F1~F6({BUTTON_EVENT})\u001b[0m")
except Exception as e:
    print(f"\u001b[31;1m[錯誤] 虛擬手把載入失敗: {e}\u001b[0m")
    sys.exit(1)

# 狀態儲存
state = {'LX': 0, 'LY': 0, 'RX': 0, 'RY': 0, 'LT': 0, 'RT': 0}

def hex_to_int(hex_str):
    """處理 Linux 底層的 32 位元有號十六進位負數轉換"""
    try:
        val = int(hex_str, 16)
        if val > 0x7FFFFFFF:
            val -= 0x100000000
        return val
    except:
        return 0

# 啟動 ADB 監聽機制
print("正在建立 ADB 雙通道完整資料流...")
adb_cmd = ['adb', 'shell', 'getevent', '-l']

try:
    process = subprocess.Popen(adb_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
    print("\u001b[32;1m[成功] 串流已建立！RM700 所有按鍵已就緒。\u001b[0m")
except FileNotFoundError:
    print("\u001b[31;1m[錯誤] 找不到 adb.exe，請確認環境變數。\u001b[0m")
    sys.exit(1)

try:
    for line in process.stdout:
        line = line.strip()
        if not line:
            continue
            
        parts = line.split()
        if len(parts) < 4:
            continue
            
        device = parts[0].replace(":", "")  
        ev_type = parts[1]                 
        code = parts[2]                    
        value_hex = parts[3]               
        
        # ════════════ 1. 處理 event7：搖桿、波輪、五維鍵 ════════════
        if JOYSTICK_EVENT in device and ev_type == "EV_ABS":
            val = hex_to_int(value_hex)
            
            # 搖桿與波輪直通
            if code == "ABS_X":    state['LX'] = val
            elif code == "ABS_Y":  state['LY'] = val
            elif code == "ABS_Z":  state['LT'] = val   
            elif code == "ABS_RX": state['RX'] = val
            elif code == "ABS_RY": state['RY'] = val
            elif code == "ABS_RZ": state['RT'] = val   
                
            # 五維鍵對應獨立 A/B/X/Y 鍵
            elif code == "ABS_HAT0X":
                if val == -1:
                    gamepad.press_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_X)
                    gamepad.release_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_B)
                elif val == 1:
                    gamepad.press_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_B)
                    gamepad.release_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_X)
                else:
                    gamepad.release_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_X)
                    gamepad.release_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_B)
            elif code == "ABS_HAT0Y":
                if val == -1:
                    gamepad.press_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_Y)
                    gamepad.release_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_A)
                elif val == 1:
                    gamepad.press_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_A)
                    gamepad.release_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_Y)
                else:
                    gamepad.release_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_Y)
                    gamepad.release_button(vg.XUSB_BUTTON.XUSB_GAMEPAD_A)
            
            # 更新手把狀態
            gamepad.left_joystick(x_value=max(-32768, min(32767, state['LX'])), y_value=max(-32768, min(32767, -state['LY'])))
            gamepad.right_joystick(x_value=max(-32768, min(32767, state['RX'])), y_value=max(-32768, min(32767, -state['RY'])))
            gamepad.left_trigger(value=max(0, min(255, state['LT'])))
            gamepad.right_trigger(value=max(0, min(255, state['RT'])))
            gamepad.update()
            
            # 狀態顯示
            print(f"\r[監聽中] LX: {state['LX']:6d} | LY: {state['LY']:6d} | RX: {state['RX']:6d} | RY: {state['RY']:6d} | 左輪: {state['LT']:3d} | 右輪: {state['RT']:3d}", end="", flush=True)

        # ════════════ 2. 處理 event6：物理 GPIO 按鍵 (F1 ~ F6 全解鎖) ════════════
        elif BUTTON_EVENT in device and ev_type == "EV_KEY":
            is_down = (value_hex != "00000000" and value_hex.upper() != "UP")
            target_button = None
            
            # 使用優化的簡潔型對應梯隊 (支援名稱與底層十六進位碼)
            if code == "KEY_F1" or code == "003b":
                target_button = vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_SHOULDER  # LB
            elif code == "KEY_F2" or code == "003c":
                target_button = vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_SHOULDER # RB
            elif code == "KEY_F3" or code == "003d":
                target_button = vg.XUSB_BUTTON.XUSB_GAMEPAD_BACK           # BACK
            elif code == "KEY_F4" or code == "003e":
                target_button = vg.XUSB_BUTTON.XUSB_GAMEPAD_START          # START
            elif code == "KEY_F5" or code == "003f":
                target_button = vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_THUMB     # L3 (左搖桿下壓)
            elif code == "KEY_F6" or code == "0040":
                target_button = vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_THUMB    # R3 (右搖桿下壓)
                
            # 如果成功比對到按鍵，進行動態觸發
            if target_button is not None:
                if is_down:
                    gamepad.press_button(target_button)
                else:
                    gamepad.release_button(target_button)
                gamepad.update()

            # 按鍵雷達（保留，方便查看實際按下了哪個 F 按鍵）
            action_str = "\u001b[32;1m按下\u001b[0m" if is_down else "\u001b[31;1m放開\u001b[0m"
            print(f"\n\u001b[33;1m[偵測到按鍵] 代碼: {code} | 動作: {action_str}\u001b[0m")

except KeyboardInterrupt:
    print("\n\n\u001b[31;1m安全退出中...\u001b[0m")
finally:
    process.terminate()
    sys.exit()