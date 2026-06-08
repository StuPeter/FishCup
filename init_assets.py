import os
import shutil

# 定义源文件路径 (刚刚生成的图片)
SRC_DIR = r"C:\Users\quanq\.gemini\antigravity\brain\a057c6af-70a4-4455-a384-9d58585f9a18"
REMOTE_SRC = os.path.join(SRC_DIR, "retro_remote_1780930880401.png")
LIVING_SRC = os.path.join(SRC_DIR, "scene_living_1780930902107.png")
CYBER_SRC = os.path.join(SRC_DIR, "scene_cyber_1780930923458.png")
SPACE_SRC = os.path.join(SRC_DIR, "scene_space_1780930944875.png")

# 定义目标文件夹
DEST_DIR = r"d:\Users\quanq\Documents\Code\VibeCoding\FishCup"
ASSETS_DIR = os.path.join(DEST_DIR, "assets")
WALLPAPERS_DIR = os.path.join(ASSETS_DIR, "wallpapers")

def main():
    # 1. 创建目标目录
    os.makedirs(WALLPAPERS_DIR, exist_ok=True)
    print("创建目录结构完成...")

    # 2. 复制壁纸
    shutil.copy2(LIVING_SRC, os.path.join(WALLPAPERS_DIR, "scene_living.png"))
    shutil.copy2(CYBER_SRC, os.path.join(WALLPAPERS_DIR, "scene_cyber.png"))
    shutil.copy2(SPACE_SRC, os.path.join(WALLPAPERS_DIR, "scene_space.png"))
    print("壁纸资源复制完成...")

    # 3. 处理遥控器背景为透明 (去背)
    print("正在处理遥控器图片背景透明化...")
    try:
        from PIL import Image
        img = Image.open(REMOTE_SRC)
        img = img.convert("RGBA")
        
        datas = img.getdata()
        newData = []
        for item in datas:
            # 识别白色/接近白色的背景 (RGB均大于240且彼此接近)
            r, g, b, a = item
            if r > 240 and g > 240 and b > 240:
                # 设为完全透明
                newData.append((255, 255, 255, 0))
            else:
                newData.append(item)
                
        img.putdata(newData)
        # 裁剪遥控器多余的透明边缘 (让窗口更紧凑)
        bbox = img.getbbox()
        if bbox:
            img = img.crop(bbox)
            
        img.save(os.path.join(ASSETS_DIR, "remote_bg.png"), "PNG")
        print("遥控器去背与裁剪处理完成，保存为 assets/remote_bg.png")
    except ImportError:
        print("Pillow 库未安装，将直接复制原图。建议在 conda 环境中运行: pip install Pillow 来处理透明背景。")
        shutil.copy2(REMOTE_SRC, os.path.join(ASSETS_DIR, "remote_bg.png"))

if __name__ == "__main__":
    main()
