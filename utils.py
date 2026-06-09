import os
import ctypes

# Windows 虚拟键码 (Virtual Key Codes)
VK_VOLUME_MUTE = 0xAD       # 电脑静音
VK_VOLUME_DOWN = 0xAE       # 电脑音量减
VK_VOLUME_UP = 0xAF         # 电脑音量加
VK_MEDIA_PLAY_PAUSE = 0xB3  # 全局播放/暂停 (常用于控制网页视频画中画)

# keybd_event 标志
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002

def _simulate_key(vk_code):
    """模拟按下并释放指定的虚拟键码"""
    try:
        # 按下键
        ctypes.windll.user32.keybd_event(vk_code, 0, KEYEVENTF_EXTENDEDKEY, 0)
        # 释放键
        ctypes.windll.user32.keybd_event(vk_code, 0, KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP, 0)
        return True
    except Exception as e:
        print(f"Failed to simulate keypress for {vk_code}: {e}")
        return False

def set_wallpaper(image_path):
    """
    修改 Windows 桌面壁纸，强制设置为拉伸样式以填充不同分辨率的屏幕，避免黑边
    image_path: 壁纸图片的绝对路径
    """
    if not os.path.exists(image_path):
        print(f"Error: Wallpaper path does not exist: {image_path}")
        return False
    
    # Windows API 必须接收绝对路径
    abs_path = os.path.abspath(image_path)
    
    # 通过注册表将壁纸样式设为拉伸 (Stretch: WallpaperStyle="2", TileWallpaper="0")
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop", 0, winreg.KEY_SET_VALUE)
        winreg.SetValueEx(key, "WallpaperStyle", 0, winreg.REG_SZ, "2")
        winreg.SetValueEx(key, "TileWallpaper", 0, winreg.REG_SZ, "0")
        winreg.CloseKey(key)
    except Exception as e:
        print(f"Failed to set wallpaper style in registry: {e}")
    
    # SPI_SETDESKWALLPAPER = 20
    # SPIF_UPDATEINIFILE = 0x01
    # SPIF_SENDCHANGE = 0x02
    # 结合起来 3 代表更新 ini 配置文件并广播系统变更，这样壁纸能立刻刷新
    try:
        result = ctypes.windll.user32.SystemParametersInfoW(20, 0, abs_path, 3)
        return bool(result)
    except Exception as e:
        print(f"Failed to set wallpaper: {e}")
        return False

def volume_up():
    """增加系统音量"""
    return _simulate_key(VK_VOLUME_UP)

def volume_down():
    """减小系统音量"""
    return _simulate_key(VK_VOLUME_DOWN)

def toggle_mute():
    """一键静音/恢复静音"""
    return _simulate_key(VK_VOLUME_MUTE)

def pause_media():
    """暂停/播放媒体 (用来暂停网页画中画视频)"""
    return _simulate_key(VK_MEDIA_PLAY_PAUSE)
