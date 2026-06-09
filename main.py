import os
import sys
import winsound
from PyQt5 import QtCore, QtGui, QtWidgets

import config
import utils

def get_base_dir():
    """获取资源基准目录。如果是打包后的 EXE 运行态，返回 EXE 所在文件夹；如果是源码开发态，返回脚本所在文件夹。"""
    if getattr(sys, 'frozen', False):
        # PyInstaller 打包后的运行态，sys.executable 是 exe 的绝对路径
        return os.path.dirname(sys.executable)
    else:
        # 开发源码运行态
        return os.path.dirname(os.path.abspath(__file__))

class DragButton(QtWidgets.QPushButton):
    """
    可拖动的自定义遥控器按钮。
    在普通模式下，表现为隐形/发光交互热区；
    在调试模式下，呈现虚线框并支持鼠标拖拽调整位置。
    """
    clicked_signal = QtCore.pyqtSignal(str)
    position_changed = QtCore.pyqtSignal(str, int, int)

    def __init__(self, name, info, parent=None):
        super().__init__(parent)
        self.name = name
        self.label = info.get("label", "")
        self.size_val = info.get("size", 25)
        self.is_debug_mode = False
        
        # 传入的已经是换算过当前分辨率的渲染物理坐标
        self.x_coord = info.get("x", 100)
        self.y_coord = info.get("y", 100)
        
        self.drag_start_pos = None
        self.setMouseTracking(True)
        self.update_style()
        self.setGeometry(self.x_coord - self.size_val // 2, self.y_coord - self.size_val // 2, self.size_val, self.size_val)
        
        # 设置显示图标/文本
        self.setText(self.label)

    def set_debug_mode(self, enabled):
        self.is_debug_mode = enabled
        self.update_style()

    def update_style(self):
        # 字体大小随按钮等比缩放
        font = QtGui.QFont("Microsoft YaHei", int(self.size_val * 0.45))
        self.setFont(font)
        
        if self.is_debug_mode:
            # 调试模式：显示红色虚线边框，半透明红底，方便识别
            self.setStyleSheet(f"""
                QPushButton {{
                    border: 2px dashed #ff3333;
                    border-radius: {self.size_val // 2}px;
                    background-color: rgba(255, 50, 50, 0.4);
                    color: white;
                }}
            """)
        else:
            # 普通模式：极简半透明，Hover 时呼吸发光效果
            self.setStyleSheet(f"""
                QPushButton {{
                    border: none;
                    border-radius: {self.size_val // 2}px;
                    background-color: rgba(255, 255, 255, 0.05);
                    color: rgba(255, 255, 255, 0.8);
                }}
                QPushButton:hover {{
                    background-color: rgba(255, 0, 0, 0.4);
                    color: white;
                    /* 红外线发光暗示 */
                    border: 1px solid rgba(255, 0, 0, 0.8);
                }}
                QPushButton:pressed {{
                    background-color: rgba(255, 0, 0, 0.8);
                    color: #ffffff;
                }}
            """)

    def mousePressEvent(self, event):
        if self.is_debug_mode and event.button() == QtCore.Qt.LeftButton:
            self.drag_start_pos = event.pos()
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.is_debug_mode and self.drag_start_pos is not None:
            # 拖拽移动
            new_pos = self.mapToParent(event.pos()) - self.drag_start_pos
            # 限制在父窗口内部
            parent_w = self.parent().width()
            parent_h = self.parent().height()
            
            # 计算按钮中心点新坐标
            cx = max(self.size_val // 2, min(parent_w - self.size_val // 2, new_pos.x() + self.size_val // 2))
            cy = max(self.size_val // 2, min(parent_h - self.size_val // 2, new_pos.y() + self.size_val // 2))
            
            self.x_coord = cx
            self.y_coord = cy
            self.move(cx - self.size_val // 2, cy - self.size_val // 2)
            self.position_changed.emit(self.name, self.x_coord, self.y_coord)
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.is_debug_mode:
            self.drag_start_pos = None
            event.accept()
        else:
            # 触发 Beep 按键音效
            try:
                winsound.Beep(2200, 35)
            except Exception:
                pass
            super().mouseReleaseEvent(event)
            self.clicked_signal.emit(self.name)


class FishTVRemote(QtWidgets.QWidget):
    """
    FishTV 桌面拟物悬浮遥控器
    """
    def __init__(self):
        super().__init__()
        # 加载配置
        self.config_data = config.load_config()
        self.buttons_info = self.config_data.get("buttons", {})
        
        # 遥控器尺寸
        self.widget_width = self.config_data.get("width", 280)
        self.widget_height = self.config_data.get("height", 272)
        
        # 调试模式标志 (是否允许拖拽按键)
        self.debug_mode = False
        
        # 拖拽窗口的临时坐标
        self.drag_position = None
        
        # 贴边自动隐藏的动画及状态变量
        self.edge_snap_threshold = 50  # 贴边触发像素距离
        
        # “半露出收纳”设计：隐藏时露出遥控器的一半尺寸，保障极佳的唤醒灵敏度与美观的卡带造型
        self.edge_visible_width = self.widget_width // 2
        self.edge_visible_height = self.widget_height // 2
        
        self.snap_state = "NONE"       # 贴边状态 "NONE"/"LEFT"/"RIGHT"/"TOP"/"BOTTOM"
        self.expanded_pos = None       # 展开时的原始坐标点
        self.snapped_screen_geo = None # 锁定的屏幕物理边界，防止缩回时中心点漂移导致计算错误
        
        # 初始化动画器 (作用于窗口的 pos 属性)
        self.anim = QtCore.QPropertyAnimation(self, b"pos")
        self.anim.setDuration(220)
        self.anim.setEasingCurve(QtCore.QEasingCurve.OutCubic)

        # 悬停状态检测定时器 (核心：利用全局鼠标物理坐标碰撞，彻底干掉透明异形窗在动画滑行中的抖动鬼畜)
        self.hover_timer = QtCore.QTimer(self)
        self.hover_timer.setInterval(100)  # 100ms 轮询一次
        self.hover_timer.timeout.connect(self.check_hover_state)
        self.is_hidden = False  # 隐藏状态标志 (True时暂时关闭透明穿透，确保100%可Hover唤醒)
        
        self.init_ui()
        self.init_wallpapers()

    def init_ui(self):
        # 窗口无边框、置顶、背景透明
        self.setWindowFlags(QtCore.Qt.FramelessWindowHint | QtCore.Qt.WindowStaysOnTopHint | QtCore.Qt.SubWindow)
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground, True)
        self.setFixedSize(self.widget_width, self.widget_height)
        self.setMouseTracking(True)
        
        # 载入遥控器背景贴图 (用于绘制与Alpha点击穿透检测)
        self.bg_image_path = os.path.join(get_base_dir(), "assets", "remote_bg.png")
        if os.path.exists(self.bg_image_path):
            self.raw_image = QtGui.QImage(self.bg_image_path)
            self.bg_pixmap = QtGui.QPixmap.fromImage(self.raw_image)
        else:
            print(f"Error: Background image not found: {self.bg_image_path}")
            # 兜底：若无图片，画个纯黑矩形
            self.raw_image = QtGui.QImage(self.widget_width, self.widget_height, QtGui.QImage.Format_ARGB32)
            self.raw_image.fill(QtGui.QColor(0, 0, 0, 200))
            self.bg_pixmap = QtGui.QPixmap.fromImage(self.raw_image)
            
        # 渲染按钮 (基于 280 基准尺寸进行无损绝对渲染位置换算)
        scale_ratio = self.widget_width / 280.0
        self.buttons = {}
        for btn_name, btn_info in self.buttons_info.items():
            btn_size = int(btn_info["size"] * scale_ratio)
            
            # 边界容错限位：强制将按钮物理坐标限制在当前窗口可见区域之内，留出 10px 安全边界 (拯救出界失联按钮)
            px = int(btn_info["x"] * scale_ratio)
            py = int(btn_info["y"] * scale_ratio)
            
            x_min = btn_size // 2 + 10
            x_max = self.widget_width - btn_size // 2 - 10
            y_min = btn_size // 2 + 10
            y_max = self.widget_height - btn_size // 2 - 10
            
            render_info = {
                "x": max(x_min, min(x_max, px)),
                "y": max(y_min, min(y_max, py)),
                "size": btn_size,
                "label": btn_info["label"]
            }
            btn = DragButton(btn_name, render_info, self)
            btn.clicked_signal.connect(self.on_button_clicked)
            btn.position_changed.connect(self.on_button_moved)
            self.buttons[btn_name] = btn
            
        # 初始定位到屏幕右侧偏下
        screen = QtWidgets.QApplication.primaryScreen().geometry()
        self.move(screen.width() - self.width() - 80, screen.height() - self.height() - 150)
        
        # 防失联兜底：如果检测到当前遥控器中心不在任何可用显示器内，强制复位到主屏中央
        current_screen = QtWidgets.QApplication.screenAt(self.geometry().center())
        if not current_screen:
            main_screen = QtWidgets.QApplication.primaryScreen().geometry()
            self.move((main_screen.width() - self.width()) // 2, (main_screen.height() - self.height()) // 2)
            
        self.show()

    def init_wallpapers(self):
        """扫描 assets/wallpapers 文件夹下的所有图片，进行循环切换"""
        self.wp_dir = os.path.join(get_base_dir(), "assets", "wallpapers")
        self.wallpaper_list = []
        self.current_wp_index = -1
        
        if os.path.exists(self.wp_dir):
            valid_exts = {".png", ".jpg", ".jpeg", ".bmp"}
            try:
                for f in sorted(os.listdir(self.wp_dir)):
                    ext = os.path.splitext(f)[1].lower()
                    if ext in valid_exts:
                        self.wallpaper_list.append(os.path.join(self.wp_dir, f))
            except Exception as e:
                print(f"Error scanning wallpapers: {e}")
                
        print(f"Scanned {len(self.wallpaper_list)} wallpapers from assets/wallpapers.")

    def switch_wallpaper(self, direction):
        """轮播切换桌面壁纸 (direction: 1 表示下一个，-1 表示上一个)"""
        if not self.wallpaper_list:
            print("No wallpapers found in assets/wallpapers!")
            return
            
        if self.current_wp_index == -1:
            self.current_wp_index = 0
        else:
            self.current_wp_index = (self.current_wp_index + direction) % len(self.wallpaper_list)
            
        wp_path = self.wallpaper_list[self.current_wp_index]
        success = utils.set_wallpaper(wp_path)
        if success:
            filename = os.path.basename(wp_path)
            print(f"成功切换至壁纸: {filename} (索引: {self.current_wp_index})")
        else:
            print(f"切换壁纸失败: {wp_path}")

    def paintEvent(self, event):
        """绘制带Alpha通道的遥控器贴图"""
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        painter.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)
        painter.drawPixmap(self.rect(), self.bg_pixmap)

    def wheelEvent(self, event):
        """鼠标滚轮实现无级缩放遥控器大小 (基于 280 基准尺寸无损等比映射)"""
        angle = event.angleDelta().y()
        factor = 1.05 if angle > 0 else 0.95
        
        old_w = self.width()
        old_h = self.height()
        new_w = int(old_w * factor)
        new_h = int(old_h * factor)
        
        # 限制遥控器缩放的合理尺寸区间
        if 150 <= new_w <= 800:
            self.widget_width = new_w
            self.widget_height = new_h
            self.setFixedSize(new_w, new_h)
            
            # 更新配置文件宽和高
            self.config_data["width"] = new_w
            self.config_data["height"] = new_h
            
            # 同步等比更新露出尺寸
            self.edge_visible_width = new_w // 2
            self.edge_visible_height = new_h // 2
            
            # 计算无损相对基准(280)的最新比例
            scale_ratio = new_w / 280.0
            
            # 基于最初无损配置坐标等比计算最新绝对像素位置，并应用窗口边界限位保护
            for name, btn in self.buttons.items():
                base_info = self.buttons_info.get(name)
                if base_info:
                    btn_size = int(base_info["size"] * scale_ratio)
                    
                    px = int(base_info["x"] * scale_ratio)
                    py = int(base_info["y"] * scale_ratio)
                    
                    # 边界安全限位，留出 5px 边缘安全区
                    x_min = btn_size // 2 + 5
                    x_max = new_w - btn_size // 2 - 5
                    y_min = btn_size // 2 + 5
                    y_max = new_h - btn_size // 2 - 5
                    
                    btn.x_coord = max(x_min, min(x_max, px))
                    btn.y_coord = max(y_min, min(y_max, py))
                    btn.size_val = btn_size
                    
                    btn.setGeometry(btn.x_coord - btn.size_val // 2, btn.y_coord - btn.size_val // 2, btn.size_val, btn.size_val)
                    btn.update_style()
            
            config.save_config(self.config_data)
            self.update()
            event.accept()

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            # 若处于隐藏状态，点击 100% 能够滑出，不进行透明度过滤
            if self.snap_state != "NONE" and self.is_hidden:
                self.slide_to(self.expanded_pos, target_is_hidden=False)
                self.hover_timer.start()
                event.accept()
                return
                
            pos = event.pos()
            img_x = int(pos.x() * self.raw_image.width() / self.width())
            img_y = int(pos.y() * self.raw_image.height() / self.height())
            
            if 0 <= img_x < self.raw_image.width() and 0 <= img_y < self.raw_image.height():
                pixel_color = self.raw_image.pixelColor(img_x, img_y)
                if pixel_color.alpha() < 15:
                    event.ignore()
                    return
            
            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.drag_position is not None and event.buttons() == QtCore.Qt.LeftButton:
            # 拖动时关闭吸附动效与锁定，防止移动打架
            self.anim.stop()
            self.hover_timer.stop()
            self.snap_state = "NONE"
            self.snapped_screen_geo = None
            self.move(event.globalPos() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_position = None
        event.accept()
        # 松手，检测边缘吸附
        self.check_edge_snapping()

    def check_edge_snapping(self):
        """检测窗口是否贴近屏幕边缘，并触发自动隐藏"""
        if self.debug_mode:
            return
            
        screen = QtWidgets.QApplication.screenAt(self.geometry().center())
        if not screen:
            screen = QtWidgets.QApplication.primaryScreen()
        self.snapped_screen_geo = screen.geometry()
        
        w_rect = self.geometry()
        
        screen_x = self.snapped_screen_geo.x()
        screen_y = self.snapped_screen_geo.y()
        screen_w = self.snapped_screen_geo.width()
        screen_h = self.snapped_screen_geo.height()
        
        dist_left = w_rect.left() - screen_x
        dist_right = (screen_x + screen_w) - w_rect.right()
        dist_top = w_rect.top() - screen_y
        dist_bottom = (screen_y + screen_h) - w_rect.bottom()
        
        if dist_right < self.edge_snap_threshold:
            self.snap_state = "RIGHT"
            self.expanded_pos = QtCore.QPoint(screen_x + screen_w - self.width(), w_rect.top())
            self.slide_to(QtCore.QPoint(screen_x + screen_w - self.edge_visible_width, w_rect.top()), target_is_hidden=True)
            self.hover_timer.start()
        elif dist_left < self.edge_snap_threshold:
            self.snap_state = "LEFT"
            self.expanded_pos = QtCore.QPoint(screen_x, w_rect.top())
            self.slide_to(QtCore.QPoint(screen_x - self.width() + self.edge_visible_width, w_rect.top()), target_is_hidden=True)
            self.hover_timer.start()
        elif dist_top < self.edge_snap_threshold:
            self.snap_state = "TOP"
            self.expanded_pos = QtCore.QPoint(w_rect.left(), screen_y)
            self.slide_to(QtCore.QPoint(w_rect.left(), screen_y - self.height() + self.edge_visible_height), target_is_hidden=True)
            self.hover_timer.start()
        elif dist_bottom < self.edge_snap_threshold:
            self.snap_state = "BOTTOM"
            self.expanded_pos = QtCore.QPoint(w_rect.left(), screen_y + screen_h - self.height())
            self.slide_to(QtCore.QPoint(w_rect.left(), screen_y + screen_h - self.edge_visible_height), target_is_hidden=True)
            self.hover_timer.start()
        else:
            self.snap_state = "NONE"
            self.expanded_pos = None
            self.snapped_screen_geo = None
            self.hover_timer.stop()

    def slide_to(self, target_pos, target_is_hidden):
        """平滑滑行到指定位置"""
        self.anim.stop()
        self.anim.setStartValue(self.pos())
        self.anim.setEndValue(target_pos)
        
        if not target_is_hidden:
            self.is_hidden = False
            
        def on_finished():
            if target_is_hidden:
                self.is_hidden = True
                
        try:
            self.anim.finished.disconnect()
        except TypeError:
            pass
        self.anim.finished.connect(on_finished)
        self.anim.start()

    def enterEvent(self, event):
        """鼠标物理滑入"""
        super().enterEvent(event)
        if self.debug_mode:
            return
            
        if self.snap_state != "NONE" and self.expanded_pos is not None:
            self.slide_to(self.expanded_pos, target_is_hidden=False)
            
        self.hover_timer.start()

    def leaveEvent(self, event):
        """鼠标离开"""
        super().leaveEvent(event)
        # 一切缩回逻辑均由 hover_timer 绝对轮询托管
        pass

    def check_hover_state(self):
        """核心防抖算法：通过全局物理鼠标位置判断是否应该缩回"""
        if self.debug_mode or self.snap_state == "NONE":
            self.hover_timer.stop()
            return
            
        cursor_pos = QtGui.QCursor.pos()
        
        w_rect = self.geometry()
        if self.expanded_pos is not None:
            x = self.expanded_pos.x()
            y = self.expanded_pos.y()
        else:
            x = w_rect.x()
            y = w_rect.y()
            
        padding = 20
        expanded_rect = QtCore.QRect(
            x - padding, 
            y - padding, 
            self.width() + padding * 2, 
            self.height() + padding * 2
        )
        
        if not expanded_rect.contains(cursor_pos):
            self.hover_timer.stop()
            self.do_slide_hide()

    def do_slide_hide(self):
        """真正执行向外滑入收纳的动画"""
        if self.debug_mode or self.snap_state == "NONE" or self.snapped_screen_geo is None:
            return
            
        screen_x = self.snapped_screen_geo.x()
        screen_y = self.snapped_screen_geo.y()
        screen_w = self.snapped_screen_geo.width()
        screen_h = self.snapped_screen_geo.height()
        
        target_pos = self.pos()
        if self.snap_state == "RIGHT":
            target_pos = QtCore.QPoint(screen_x + screen_w - self.edge_visible_width, self.y())
        elif self.snap_state == "LEFT":
            target_pos = QtCore.QPoint(screen_x - self.width() + self.edge_visible_width, self.y())
        elif self.snap_state == "TOP":
            target_pos = QtCore.QPoint(self.x(), screen_y - self.height() + self.edge_visible_height)
        elif self.snap_state == "BOTTOM":
            target_pos = QtCore.QPoint(self.x(), screen_y + screen_h - self.edge_visible_height)
            
        self.slide_to(target_pos, target_is_hidden=True)

    def contextMenuEvent(self, event):
        """右键菜单功能"""
        menu = QtWidgets.QMenu(self)
        
        debug_action = menu.addAction("🔧 调整按键位置" if not self.debug_mode else "💾 保存并锁定按键")
        menu.addSeparator()
        
        is_on_top = bool(self.windowFlags() & QtCore.Qt.WindowStaysOnTopHint)
        ontop_action = menu.addAction("📌 取消置顶" if is_on_top else "📌 窗口置顶")
        
        about_action = menu.addAction("ℹ️ 关于 摸鱼TV")
        menu.addSeparator()
        
        exit_action = menu.addAction("❌ 退出遥控器")
        
        action = menu.exec_(self.mapToGlobal(event.pos()))
        
        if action == debug_action:
            self.toggle_debug_mode()
        elif action == ontop_action:
            self.toggle_ontop(is_on_top)
        elif action == about_action:
            self.show_about_dialog()
        elif action == exit_action:
            sys.exit(0)

    def show_about_dialog(self):
        """弹出精美的关于摸鱼TV对话框"""
        msg_box = QtWidgets.QMessageBox(self)
        msg_box.setWindowTitle("关于 摸鱼TV")
        
        # 加载并缩放窗口的icon以设置为弹窗图标
        icon_path = os.path.join(get_base_dir(), "icon.ico")
        if os.path.exists(icon_path):
            pixmap = QtGui.QPixmap(icon_path)
            # 缩放到48x48，平滑缩放
            pixmap = pixmap.scaled(48, 48, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
            msg_box.setIconPixmap(pixmap)
        else:
            msg_box.setIcon(QtWidgets.QMessageBox.Information)
            
        about_text = (
            "<h3>摸鱼TV (MoYu TV)</h3>"
            "<p><b>版本:</b> v1.0.0</p>"
            "<p><b>作者邮箱:</b> <a href='mailto:a@foxqu.com'>a@foxqu.com</a></p>"
            "<p><b>功能简介:</b> 一款极其轻量的桌面拟物老电视遥控器挂件。点击场景键可极速切换带电视边框的精美壁纸；支持全局音量加减、一键静音、一键播放/暂停网页多媒体视频。支持滚轮等比无级缩放与边缘防抖吸附收纳。</p>"
            "<p style='color: #666666; font-size: 11px;'>Copyright &copy; 2026 a@foxqu.com. All rights reserved.</p>"
        )
        msg_box.setText(about_text)
        
        # 统一美观的OK按钮
        ok_button = msg_box.addButton("确定", QtWidgets.QMessageBox.AcceptRole)
        msg_box.exec_()

    def toggle_debug_mode(self):
        self.debug_mode = not self.debug_mode
        for btn in self.buttons.values():
            btn.set_debug_mode(self.debug_mode)
            
        if not self.debug_mode:
            config.save_config(self.config_data)
            QtWidgets.QMessageBox.information(self, "提示", "按键坐标已成功保存并锁定！")

    def toggle_ontop(self, currently_on_top):
        if currently_on_top:
            self.setWindowFlags(self.windowFlags() & ~QtCore.Qt.WindowStaysOnTopHint)
        else:
            self.setWindowFlags(self.windowFlags() | QtCore.Qt.WindowStaysOnTopHint)
        self.show()

    def on_button_moved(self, name, cx, cy):
        """实时更新按钮位置数据 (逆向物理坐标转换为无损基准比例坐标)"""
        if name in self.buttons_info:
            scale_ratio = self.width() / 280.0
            # 逆向无损换算，保存至基准信息中，防止拖拽偏离
            self.buttons_info[name]["x"] = cx / scale_ratio
            self.buttons_info[name]["y"] = cy / scale_ratio

    def on_button_clicked(self, name):
        print(f"Clicked Remote Button: {name}")
        
        if name == "Power":
            utils.pause_media()
        elif name == "VolUp":
            utils.volume_up()
        elif name == "VolDown":
            utils.volume_down()
        elif name == "Mute":
            utils.toggle_mute()
        elif name == "PrevWall":
            self.switch_wallpaper(direction=-1)
        elif name == "NextWall":
            self.switch_wallpaper(direction=1)


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    app.setStyle("Fusion")
    remote = FishTVRemote()
    sys.exit(app.exec_())
