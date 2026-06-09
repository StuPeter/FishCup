import os
import sys

# 生成的 PNG 图标源文件路径
SRC_PNG = r"C:\Users\quanq\.gemini\antigravity\brain\a057c6af-70a4-4455-a384-9d58585f9a18\app_icon_1780937657817.png"
DEST_ICO = "icon.ico"

def make_ico():
    print("正在生成 icon.ico 图标文件...")
    try:
        from PIL import Image
        if not os.path.exists(SRC_PNG):
            print(f"Error: 找不到源图标图片: {SRC_PNG}")
            return False
            
        img = Image.open(SRC_PNG)
        # 转换并存储为 ICO 格式，包含多个标准的 Windows 图标分辨率尺寸
        icon_sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
        img.save(DEST_ICO, format="ICO", sizes=icon_sizes)
        print(f"成功生成图标并保存为: {os.path.abspath(DEST_ICO)}")
        return True
    except ImportError:
        print("Pillow 库未安装。尝试安装: pip install Pillow")
        return False
    except Exception as e:
        print(f"生成图标出错: {e}")
        return False

def check_pyinstaller():
    print("\n检查 pyinstaller 安装状态...")
    try:
        import PyInstaller
        print(f"PyInstaller 已安装 (版本: {PyInstaller.__version__})")
    except ImportError:
        print("当前环境未检测到 PyInstaller，正在尝试自动安装...")
        import subprocess
        try:
            subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller"], check=True)
            print("PyInstaller 自动安装完成！")
        except Exception as e:
            print(f"PyInstaller 自动安装失败，请手动运行命令: pip install pyinstaller\n错误详情: {e}")

if __name__ == "__main__":
    make_ico()
    check_pyinstaller()
    
    print("\n======= 打包编译命令说明 =======")
    print("您可以直接在终端中运行以下命令进行打包：")
    print(f'pyinstaller --clean main.spec')
    print("================================")
