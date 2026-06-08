import os
import json

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

# 遥控器缩放后的默认尺寸
DEFAULT_WIDTH = 280
DEFAULT_HEIGHT = 272  # 保持 1024:996 的近 1:1 比例

# 默认按钮坐标 (基于 280x272 尺寸)
DEFAULT_BUTTONS = {
    "Power": {"x": 140, "y": 50, "size": 30, "label": "🔴"},
    "PrevWall": {"x": 90, "y": 110, "size": 25, "label": "◀"},
    "NextWall": {"x": 190, "y": 110, "size": 25, "label": "▶"},
    "VolUp": {"x": 95, "y": 170, "size": 28, "label": "➕"},
    "VolDown": {"x": 185, "y": 170, "size": 28, "label": "➖"},
    "Mute": {"x": 140, "y": 220, "size": 25, "label": "🔇"}
}

def load_config():
    """加载配置文件，若不存在则创建默认配置"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                
                # 过滤废弃的按钮，仅保留 DEFAULT_BUTTONS 里定义的按钮键
                valid_buttons = {}
                existing_buttons = data.get("buttons", {})
                
                for k, default_info in DEFAULT_BUTTONS.items():
                    if k in existing_buttons:
                        # 保留已存在的坐标，但覆盖可能修改的 size 或 label
                        btn_info = existing_buttons[k]
                        btn_info["label"] = default_info["label"]
                        btn_info["size"] = default_info["size"]
                        valid_buttons[k] = btn_info
                    else:
                        valid_buttons[k] = default_info
                
                data["buttons"] = valid_buttons
                return data
        except Exception as e:
            print(f"Failed to load config: {e}")
            
    # 默认配置
    config_data = {
        "width": DEFAULT_WIDTH,
        "height": DEFAULT_HEIGHT,
        "buttons": DEFAULT_BUTTONS
    }
    save_config(config_data)
    return config_data

def save_config(config_data):
    """保存配置到本地 JSON 文件"""
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config_data, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Failed to save config: {e}")
        return False
