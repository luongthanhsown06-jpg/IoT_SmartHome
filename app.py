"""Nhà Thông Minh - dashboard PyQt5, nạp giao diện từ mainwindow.ui."""
from __future__ import annotations
import math, os, random, sys, time
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from PyQt5 import uic
from PyQt5.QtCore import (QAbstractAnimation, QEasingCurve, QObject, QPoint, QPointF, QRectF, Qt,
                          QTimer, QVariantAnimation, QPropertyAnimation, pyqtProperty, pyqtSignal)
from PyQt5.QtGui import (QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPen,
                         QPixmap, QPolygonF, QRadialGradient)
from PyQt5.QtWidgets import (QAbstractButton, QApplication, QButtonGroup, QFrame,
                             QGraphicsDropShadowEffect, QGraphicsOpacityEffect, QGridLayout,
                             QHBoxLayout, QLabel, QMainWindow, QPushButton, QSizePolicy,
                             QSlider, QVBoxLayout, QWidget)

WEEKDAYS = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
ROOM_ORDER = ["Tất cả", "Phòng khách", "Phòng ngủ"]
ROOM_COLORS = {"Phòng khách": "#5b9dff", "Phòng ngủ": "#a78bfa"}
LEVEL_RANGES = {"light": (1.0, 100.0), "fan": (1.0, 3.0), "ac": (16.0, 30.0)}

def clamp(v, lo, hi): return max(lo, min(hi, v))
def mix_color(c1, c2, t):
    t = clamp(t, 0.0, 1.0)
    return QColor(int(c1.red()+(c2.red()-c1.red())*t), int(c1.green()+(c2.green()-c1.green())*t),
                  int(c1.blue()+(c2.blue()-c1.blue())*t), int(c1.alpha()+(c2.alpha()-c1.alpha())*t))
def set_prop(w, name, value):
    if w.property(name) == value: return
    w.setProperty(name, value); w.style().unpolish(w); w.style().polish(w); w.update()

def draw_icon(p: QPainter, rect: QRectF, name: str, color: QColor):
    p.save(); p.setRenderHint(QPainter.Antialiasing, True)
    p.translate(rect.topLeft()); s = min(rect.width(), rect.height()) / 24.0; p.scale(s, s)
    pen = QPen(color, 2.0); pen.setCapStyle(Qt.RoundCap); pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen); p.setBrush(Qt.NoBrush)
    if name == "bulb":
        p.drawEllipse(QRectF(6, 3, 12, 12)); p.drawLine(QPointF(9.4, 17.6), QPointF(14.6, 17.6)); p.drawLine(QPointF(10.6, 20.8), QPointF(13.4, 20.8))
    elif name == "fan":
        p.setPen(Qt.NoPen); p.setBrush(color)
        for a in (0, 120, 240):
            p.save(); p.translate(12, 12); p.rotate(a); p.drawRoundedRect(QRectF(-2.2, -9.2, 4.4, 7.6), 2.0, 2.0); p.restore()
        p.setBrush(QColor("#0f1728")); p.drawEllipse(QPointF(12, 12), 2.4, 2.4); p.setBrush(color); p.drawEllipse(QPointF(12, 12), 1.3, 1.3)
    elif name == "snowflake":
        for a in (0, 60, 120):
            p.save(); p.translate(12, 12); p.rotate(a); p.drawLine(QPointF(0, -8), QPointF(0, 8))
            p.drawLine(QPointF(0, -5.2), QPointF(-2.0, -7.0)); p.drawLine(QPointF(0, -5.2), QPointF(2.0, -7.0))
            p.drawLine(QPointF(0, 5.2), QPointF(-2.0, 7.0)); p.drawLine(QPointF(0, 5.2), QPointF(2.0, 7.0)); p.restore()
    elif name == "tv":
        p.drawRoundedRect(QRectF(3, 5, 18, 12), 2.2, 2.2); p.drawLine(QPointF(8, 20), QPointF(16, 20)); p.drawLine(QPointF(10, 17), QPointF(9, 20)); p.drawLine(QPointF(14, 17), QPointF(15, 20))
    elif name == "home":
        p.drawLine(QPointF(4, 10), QPointF(12, 3)); p.drawLine(QPointF(12, 3), QPointF(20, 10)); p.drawLine(QPointF(6, 9), QPointF(6, 20)); p.drawLine(QPointF(18, 9), QPointF(18, 20)); p.drawLine(QPointF(6, 20), QPointF(18, 20)); p.drawRect(QRectF(10, 13, 4, 7))
    elif name == "thermometer":
        p.drawRoundedRect(QRectF(9, 3, 6, 11), 3, 3); p.drawEllipse(QRectF(7, 12, 10, 10)); p.drawLine(QPointF(12, 9), QPointF(12, 14)); p.setPen(Qt.NoPen); p.setBrush(color); p.drawEllipse(QPointF(12, 17), 2.8, 2.8)
    elif name == "droplet":
        path = QPainterPath(); path.moveTo(12, 3); path.cubicTo(12, 3, 5.5, 11.2, 5.5, 14.8); path.cubicTo(5.5, 18.5, 8.4, 21, 12, 21); path.cubicTo(15.6, 21, 18.5, 18.5, 18.5, 14.8); path.cubicTo(18.5, 11.2, 12, 3, 12, 3); p.drawPath(path)
    elif name == "bolt":
        pts = QPolygonF([QPointF(13, 2), QPointF(6.5, 13.5), QPointF(11, 13.5), QPointF(9, 22), QPointF(18, 9.5), QPointF(13, 9.5)]); p.setPen(Qt.NoPen); p.setBrush(color); p.drawPolygon(pts)
    p.restore()

class IconTile(QWidget):
    def __init__(self, icon_name="bulb", accent="#60a5fa", active=True, size=40, radius=12, spin=False, spin_speed=6.0, mode="plain", parent=None):
        if isinstance(icon_name, QWidget):
            parent = icon_name; icon_name, accent, active, size, radius, spin, spin_speed, mode = "bulb", "#60a5fa", True, 40, 12, False, 6.0, "plain"
        super().__init__(parent)
        self._icon_name, self._accent, self._active = str(icon_name), QColor(str(accent)), bool(active)
        self._radius, self._spin, self._spin_speed, self._mode = int(radius), bool(spin), float(spin_speed), str(mode)
        self._angle = self._phase = 0.0
        self._intensity = 1.0 if active else 0.0; self._shown = self._intensity
        self.setFixedSize(int(size), int(size))
        self._timer = QTimer(self); self._timer.setInterval(40); self._timer.timeout.connect(self._step)
        if self._needs_timer(): self._timer.start()
    def configure(self, icon_name=None, accent=None, active=None, size=None, radius=None, spin=None, spin_speed=None, mode=None):
        if icon_name is not None: self._icon_name = icon_name
        if accent is not None: self._accent = QColor(accent)
        if active is not None: self._active = active; self._intensity = 1.0 if active else 0.0; self._shown = self._intensity
        if radius is not None: self._radius = radius
        if spin is not None: self._spin = spin
        if spin_speed is not None: self._spin_speed = spin_speed
        if mode is not None: self._mode = mode
        if size is not None: self.setFixedSize(size, size)
        if self._needs_timer() and not self._timer.isActive(): self._timer.start()
        self.update()
    def _needs_timer(self):
        return (self._active and (self._spin or self._mode == "ac")) or abs(self._intensity - self._shown) > 0.004
    def _step(self):
        if self._active and self._spin: self._angle = (self._angle + self._spin_speed) % 360.0
        if self._active and self._mode == "ac": self._phase = (self._phase + 0.09) % math.tau
        diff = self._intensity - self._shown; self._shown += diff * 0.16 if abs(diff) > 0.003 else diff
        self.update()
        if not self._needs_timer(): self._timer.stop()
    def set_state(self, active, intensity=1.0):
        target = clamp(intensity, 0.0, 1.0) if active else 0.0
        if active == self._active and abs(target - self._intensity) < 1e-6: return
        self._active, self._intensity = active, target
        if not self._timer.isActive(): self._timer.start()
        self.update()
    def set_spin_speed(self, speed): self._spin_speed = max(0.0, float(speed))
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing, True)
        w, h = self.width(), self.height(); rect = QRectF(0.5, 0.5, w - 1, h - 1); center = QPointF(w / 2, h / 2); b = clamp(self._shown, 0, 1)
        off_bg, off_border, off_fg = QColor("#1a2537"), QColor("#24344b"), QColor("#7b8ba3")
        if self._mode == "light":
            if b > 0.01:
                halo_r = w * (0.40 + 0.48 * b); g = QRadialGradient(center, halo_r); hot = QColor(self._accent); hot.setAlpha(int(40 + 110 * b)); edge = QColor(self._accent); edge.setAlpha(0)
                g.setColorAt(0.0, hot); g.setColorAt(1.0, edge); p.setPen(Qt.NoPen); p.setBrush(g); p.drawEllipse(center, halo_r, halo_r)
            on_bg = QColor(self._accent); on_bg.setAlpha(int(30 + 105 * b)); on_border = QColor(self._accent); on_border.setAlpha(int(110 + 135 * b))
            on_fg = mix_color(mix_color(QColor("#8a6520"), self._accent, min(1.0, b * 1.7)), QColor("#fff9de"), max(0.0, (b - 0.48) / 0.52))
            bg, border, fg = mix_color(off_bg, on_bg, b), mix_color(off_border, on_border, b), mix_color(off_fg, on_fg, b)
        elif self._mode == "ac":
            pulse = 0.5 + 0.5 * math.sin(self._phase)
            if b > 0.01:
                halo_r = w * (0.50 + 0.14 * pulse + 0.10 * b); g = QRadialGradient(center, halo_r); icy = QColor("#7dd3fc"); icy.setAlpha(int((55 + 55 * pulse) * b)); edge = QColor(self._accent); edge.setAlpha(0)
                g.setColorAt(0.0, icy); g.setColorAt(1.0, edge); p.setPen(Qt.NoPen); p.setBrush(g); p.drawEllipse(center, halo_r, halo_r)
            on_bg = QColor(self._accent); on_bg.setAlpha(int(46 + 44 * pulse)); on_border = QColor("#7dd3fc"); on_border.setAlpha(int(135 + 70 * pulse))
            on_fg = mix_color(self._accent, QColor("#ecfcff"), 0.25 + 0.55 * pulse)
            bg, border, fg = mix_color(off_bg, on_bg, b), mix_color(off_border, on_border, b), mix_color(off_fg, on_fg, b)
        else:
            on_bg = QColor(self._accent); on_bg.setAlpha(int(34 + 24 * b) if self._mode == "fan" else 46); on_border = QColor(self._accent); on_border.setAlpha(115)
            on_fg = mix_color(self._accent, QColor("#ffffff"), 0.25) if self._mode == "fan" else self._accent
            bg, border, fg = (mix_color(off_bg, on_bg, b), mix_color(off_border, on_border, b), mix_color(off_fg, on_fg, b)) if self._active else (off_bg, off_border, off_fg)
        p.setPen(QPen(border, 1)); p.setBrush(bg); p.drawRoundedRect(rect, self._radius, self._radius)
        icon_size = w * 0.52; icon_rect = QRectF(w * 0.24, h * 0.24, icon_size, icon_size)
        if self._active and self._spin and self._icon_name == "fan":
            p.save(); p.translate(icon_rect.center()); p.rotate(self._angle); p.translate(-icon_rect.center()); draw_icon(p, icon_rect, self._icon_name, fg); p.restore()
        else:
            draw_icon(p, icon_rect, self._icon_name, fg)

class BrandMark(QWidget):
    def __init__(self, size=46, parent=None):
        if isinstance(size, QWidget): parent, size = size, 46
        super().__init__(parent); self.setFixedSize(size, size)
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing, True); rect = QRectF(0, 0, self.width(), self.height())
        g = QLinearGradient(rect.topLeft(), rect.bottomRight()); g.setColorAt(0.0, QColor("#4f7dff")); g.setColorAt(1.0, QColor("#8b5cf6"))
        p.setPen(Qt.NoPen); p.setBrush(g); p.drawRoundedRect(rect, 14, 14)
        pad = self.width() * 0.24; draw_icon(p, rect.adjusted(pad, pad, -pad, -pad), "home", QColor("#ffffff"))

class Backdrop(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent); self._phase = 0.0
        self._timer = QTimer(self); self._timer.setInterval(66); self._timer.timeout.connect(self._step); self._timer.start()
    def _step(self): self._phase += 0.024; self.update()
    def _blob(self, p, cx, cy, r, c):
        g = QRadialGradient(QPointF(cx, cy), r); g.setColorAt(0.0, c); fade = QColor(c); fade.setAlpha(0); g.setColorAt(1.0, fade)
        p.setPen(Qt.NoPen); p.setBrush(g); p.drawEllipse(QPointF(cx, cy), r, r)
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing, True); w, h = max(1, self.width()), max(1, self.height())
        p.fillRect(self.rect(), QColor("#0a0f1c")); ph = self._phase
        self._blob(p, w * (0.16 + 0.07 * math.sin(ph)), h * (0.10 + 0.06 * math.cos(ph * 0.8)), w * 0.46, QColor(79, 125, 255, 46))
        self._blob(p, w * (0.88 + 0.05 * math.cos(ph * 0.7)), h * (0.16 + 0.05 * math.sin(ph * 0.9)), w * 0.40, QColor(139, 92, 246, 42))

class LiveDot(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent); self.setFixedSize(16, 16); self._phase = 0.0
        self._timer = QTimer(self); self._timer.setInterval(45); self._timer.timeout.connect(self._tick); self._timer.start()
    def _tick(self): self._phase = (self._phase + 0.022) % 1.0; self.update()
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing, True); c = QPointF(self.width() / 2, self.height() / 2); t = self._phase
        ring = QColor("#34d399"); ring.setAlpha(int(150 * (1.0 - t))); p.setPen(QPen(ring, 1.4)); p.setBrush(Qt.NoBrush); p.drawEllipse(c, 3.2 + 4.3 * t, 3.2 + 4.3 * t)
        p.setPen(Qt.NoPen); p.setBrush(QColor("#34d399")); p.drawEllipse(c, 3.0, 3.0)

class ToggleSwitch(QAbstractButton):
    def __init__(self, accent="#60a5fa", parent=None):
        super().__init__(parent); self.setCheckable(True); self.setFixedSize(48, 28); self.setCursor(Qt.PointingHandCursor); self.setFocusPolicy(Qt.NoFocus)
        self._accent = QColor(accent); self._knob = 0.0
        self._anim = QPropertyAnimation(self, b"knob", self); self._anim.setDuration(150); self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._animate)
    def get_knob(self): return self._knob
    def set_knob(self, v): self._knob = float(v); self.update()
    knob = pyqtProperty(float, fget=get_knob, fset=set_knob)
    def _animate(self, checked):
        self._anim.stop(); self._anim.setStartValue(self._knob); self._anim.setEndValue(1.0 if checked else 0.0); self._anim.start()
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing, True); track = QRectF(1, 2, self.width() - 2, self.height() - 4); t = max(0.0, min(1.0, self._knob))
        off = QColor("#2a3952"); color = QColor(int(off.red()+(self._accent.red()-off.red())*t), int(off.green()+(self._accent.green()-off.green())*t), int(off.blue()+(self._accent.blue()-off.blue())*t))
        p.setPen(Qt.NoPen); p.setBrush(color); p.drawRoundedRect(track, track.height()/2, track.height()/2)
        knob_r = 10.0; margin = 3.0; cx = track.left() + margin + knob_r + (track.width()-2*margin-2*knob_r)*t; cy = track.center().y()
        p.setBrush(QColor(0,0,0,60)); p.drawEllipse(QPointF(cx, cy+1), knob_r, knob_r); p.setBrush(QColor("#ffffff")); p.drawEllipse(QPointF(cx, cy), knob_r, knob_r)

class KpiDisplay(QObject):
    def __init__(self, frame: QFrame, value_label: QLabel, sub_label: QLabel, parent: Optional[QObject] = None):
        super().__init__(parent); self.frame, self.value_label, self.sub_label = frame, value_label, sub_label
        self._current = 0.0; self._fmt = "{:.0f}"
        self._anim = QVariantAnimation(self); self._anim.setDuration(500); self._anim.setEasingCurve(QEasingCurve.OutCubic); self._anim.valueChanged.connect(self._on_anim)
    def _on_anim(self, value): self._current = float(value); self.value_label.setText(self._fmt.format(self._current))
    def set_value(self, value: float, fmt: str = "{:.0f}", sub: Optional[str] = None):
        if sub is not None: self.sub_label.setText(sub)
        self._fmt = fmt; target = float(value); self._anim.stop()
        if abs(target - self._current) < 1e-6: self.value_label.setText(fmt.format(self._current)); return
        self._anim.setStartValue(float(self._current)); self._anim.setEndValue(target); self._anim.start()

class FrostOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent); self.setAttribute(Qt.WA_TransparentForMouseEvents, True); self.setAttribute(Qt.WA_NoSystemBackground, True)
        self._active=False; self._shown=0.0; self._t=0.0
        self._flakes=[{"x":random.uniform(0.04,0.96),"y":random.uniform(0,1),"speed":random.uniform(0.035,0.085),"size":random.uniform(1.1,2.6),"drift":random.uniform(0.012,0.035),"phase":random.uniform(0,math.tau),"twinkle":random.uniform(1.2,2.8),"sparkle":1.0 if random.random()<0.3 else 0.0} for _ in range(18)]
        self._timer=QTimer(self); self._timer.setInterval(33); self._timer.timeout.connect(self._step)
    def set_active(self, active: bool):
        if active==self._active: return
        self._active=active
        if active and not self._timer.isActive(): self._timer.start()
        if not active and self._shown<=0.01: self._timer.stop()
        self.update()
    def _step(self):
        dt=0.033; self._t+=dt; target=1.0 if self._active else 0.0; self._shown += (target-self._shown)*0.12
        if abs(target-self._shown)<0.01: self._shown=target
        if self._shown>0.001:
            for f in self._flakes:
                f["y"] += f["speed"]*dt*(0.5+0.5*self._shown)
                if f["y"]>1.06: f["y"]=-0.06; f["x"]=random.uniform(0.04,0.96)
        self.update()
        if not self._active and self._shown<=0.01: self._timer.stop()
    def paintEvent(self, _):
        if self._shown<=0.01 or self.width()<8: return
        p=QPainter(self); p.setRenderHint(QPainter.Antialiasing, True); w,h=self.width(),self.height()
        clip=QPainterPath(); clip.addRoundedRect(QRectF(1,1,w-2,h-2),15,15); p.setClipPath(clip)
        for f in self._flakes:
            x=(f["x"]+math.sin(self._t*0.8+f["phase"])*f["drift"])*w; y=f["y"]*h
            tw=0.55+0.45*math.sin(self._t*f["twinkle"]+f["phase"]); alpha=int(180*self._shown*tw)
            if alpha<=2: continue
            r=f["size"]; halo=QColor("#bae6fd"); halo.setAlpha(int(alpha*0.26)); p.setPen(Qt.NoPen); p.setBrush(halo); p.drawEllipse(QPointF(x,y),r*2.5,r*2.5)
            if f["sparkle"]>0.5:
                arm=r*2.0; pen=QPen(QColor(240,252,255,alpha),1.0); pen.setCapStyle(Qt.RoundCap); p.setPen(pen)
                p.drawLine(QPointF(x-arm,y),QPointF(x+arm,y)); p.drawLine(QPointF(x,y-arm),QPointF(x,y+arm))
                p.setPen(Qt.NoPen); p.setBrush(QColor(255,255,255,min(255,alpha+40))); p.drawEllipse(QPointF(x,y),r*0.7,r*0.7)
            else:
                p.setBrush(QColor(236,251,255,alpha)); p.drawEllipse(QPointF(x,y),r,r)

class DeviceCard(QFrame):
    toggled = pyqtSignal(str, bool)
    level_changed = pyqtSignal(str, float)
    ACCENTS = {"light":"#fbbf24","fan":"#2dd4bf","ac":"#38bdf8","tv":"#a78bfa"}
    ICONS = {"light":"bulb","fan":"fan","ac":"snowflake","tv":"tv"}
    CONTROLS = {"light":("Độ sáng",1,100,"{:.0f}%"), "fan":("Tốc độ quạt",1,3,"{:.0f}/3"), "ac":("Nhiệt độ cài đặt",16,30,"{:.0f}°C")}
    def __init__(self, device: Optional["Device"]=None, parent: Optional[QWidget]=None):
        if isinstance(device, QWidget): parent, device = device, None
        super().__init__(parent)
        self.device_id=""; self.kind="light"; self.accent=self.ACCENTS["light"]; self._slider_style_on=None; self._fmt="{:.0f}"
        self._frost=None; self._glow_target=0.0; self._glow_t=0.0; self._glow=None; self._glow_anim=None; self._built=False
        self.setObjectName("deviceCard"); self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        if device is not None: self.init_device(device)
    def init_device(self, device: "Device") -> None:
        if self._built: return
        self._built=True; self.device_id=device.device_id; self.kind=device.kind; self.accent=self.ACCENTS.get(device.kind,"#60a5fa")
        self.setObjectName("deviceCard"); self._build_ui(); self._setup_glow()
        if self.kind=="ac":
            self._frost=FrostOverlay(self); self._frost.setGeometry(self.rect()); self._frost.lower()
    def _setup_glow(self):
        self._glow_target=0.0; self._glow_t=0.0; self._glow=QGraphicsDropShadowEffect(self); self._glow.setOffset(0,0); self._glow.setColor(QColor(0,0,0,0)); self._glow.setBlurRadius(0); self.setGraphicsEffect(self._glow)
        self._glow_anim=QVariantAnimation(self); self._glow_anim.setDuration(380); self._glow_anim.setEasingCurve(QEasingCurve.InOutCubic); self._glow_anim.valueChanged.connect(lambda v: self._apply_glow(float(v)))
    def _glow_for(self, d: "Device") -> float:
        if not d.on: return 0.0
        if self.kind=="light": return clamp(d.level/100.0,0.04,1.0)
        if self.kind=="fan": return 0.35 + 0.65*clamp((d.level-1.0)/2.0,0.0,1.0)
        if self.kind=="ac": return 0.45 + 0.55*clamp((30.0-d.level)/14.0,0.0,1.0)
        return 1.0
    def _set_glow(self, target: float):
        target=clamp(target,0.0,1.0)
        if abs(target-self._glow_target)<1e-4 and self._glow_anim.state()!=QAbstractAnimation.Running: self._apply_glow(target); return
        self._glow_target=target; self._glow_anim.stop()
        if abs(target-self._glow_t)<1e-4: self._apply_glow(target); return
        self._glow_anim.setStartValue(float(self._glow_t)); self._glow_anim.setEndValue(target); self._glow_anim.start()
    def _apply_glow(self, t: float):
        self._glow_t=t; c=QColor(self.accent); c.setAlpha(int(140*t)); self._glow.setColor(c); self._glow.setBlurRadius(2.0+32.0*t); self.update()
    def paintEvent(self, event):
        super().paintEvent(event)
        g=getattr(self,"_glow_t",0.0)
        if g<=0.01 or self.kind not in ("light","ac"): return
        p=QPainter(self); p.setRenderHint(QPainter.Antialiasing, True); clip=QPainterPath(); clip.addRoundedRect(QRectF(1,1,self.width()-2,self.height()-2),15,15); p.setClipPath(clip)
        tile=self.icon_tile.geometry(); center=QPointF(tile.center().x()+6.0, tile.center().y()+8.0)
        if self.kind=="light":
            radius=150.0+130.0*g; grad=QRadialGradient(center,radius); c0=QColor("#ffd36b"); c0.setAlpha(int(84*g)); c1=QColor("#ffb02e"); c1.setAlpha(int(30*g)); c2=QColor("#ffb02e"); c2.setAlpha(0)
            grad.setColorAt(0.0,c0); grad.setColorAt(0.45,c1); grad.setColorAt(1.0,c2); p.setPen(Qt.NoPen); p.setBrush(grad); p.drawRect(self.rect())
        else:
            radius=118.0+40.0*g; rg=QRadialGradient(center,radius); c0=QColor("#67e8f9"); c0.setAlpha(int(50*g)); c1=QColor("#38bdf8"); c1.setAlpha(0); rg.setColorAt(0.0,c0); rg.setColorAt(1.0,c1)
            p.setPen(Qt.NoPen); p.setBrush(rg); p.drawRect(self.rect())
            top_y=self.height()*0.5; grad=QLinearGradient(0,top_y,0,self.height()); g0=QColor("#7dd3fc"); g0.setAlpha(0); g1=QColor("#7dd3fc"); g1.setAlpha(int(26*g)); g2=QColor("#dbeafe"); g2.setAlpha(int(82*g))
            grad.setColorAt(0.0,g0); grad.setColorAt(0.55,g1); grad.setColorAt(1.0,g2); p.setBrush(grad); p.drawRect(QRectF(0,top_y,self.width(),self.height()-top_y))
    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._frost is not None: self._frost.setGeometry(self.rect())
    def _build_ui(self):
        root=QVBoxLayout(self); root.setContentsMargins(16,14,16,13); root.setSpacing(0)
        header=QHBoxLayout(); header.setSpacing(12)
        tile_mode={"light":"light","fan":"fan","ac":"ac"}.get(self.kind,"plain")
        self.icon_tile=IconTile(self.ICONS.get(self.kind,"bulb"), self.accent, active=False, size=40, spin=(self.kind in ("fan","ac")), spin_speed=5.0 if self.kind=="fan" else 1.2, mode=tile_mode)
        header.addWidget(self.icon_tile,0,Qt.AlignVCenter)
        titles=QVBoxLayout(); titles.setSpacing(1); self.name_label=QLabel(); self.name_label.setObjectName("deviceName"); self.status_label=QLabel(); self.status_label.setObjectName("deviceStatus")
        titles.addWidget(self.name_label); titles.addWidget(self.status_label); header.addLayout(titles,1)
        self.toggle=ToggleSwitch(self.accent); self.toggle.toggled.connect(self._on_toggle); header.addWidget(self.toggle,0,Qt.AlignVCenter); root.addLayout(header)
        root.addSpacing(11)
        self.slider=None; self.value_label=None; control=self.CONTROLS.get(self.kind)
        if control:
            caption, low, high, fmt = control; self._fmt=fmt
            cap_row=QHBoxLayout(); cap_row.setSpacing(8); cap=QLabel(caption); cap.setObjectName("controlCaption"); self.value_label=QLabel(); self.value_label.setObjectName("controlValue"); self.value_label.setAlignment(Qt.AlignRight|Qt.AlignVCenter)
            cap_row.addWidget(cap); cap_row.addStretch(1); cap_row.addWidget(self.value_label); root.addLayout(cap_row); root.addSpacing(5)
            self.slider=QSlider(Qt.Horizontal); self.slider.setRange(low,high); self.slider.setSingleStep(1); self.slider.setPageStep(1); self.slider.setFixedHeight(22); self.slider.setFocusPolicy(Qt.NoFocus); self.slider.setCursor(Qt.PointingHandCursor); self.slider.valueChanged.connect(self._on_slider); root.addWidget(self.slider)
        else:
            note=QLabel("Thiết bị chỉ hỗ trợ bật / tắt"); note.setObjectName("controlCaption"); root.addWidget(note); root.addSpacing(5); spacer=QWidget(); spacer.setFixedHeight(22); root.addWidget(spacer)
        root.addSpacing(9); divider=QFrame(); divider.setObjectName("cardDivider"); divider.setFixedHeight(1); root.addWidget(divider); root.addSpacing(8)
        footer=QHBoxLayout(); footer.setSpacing(8); pcap=QLabel("Công suất tiêu thụ"); pcap.setObjectName("powerCaption"); self.power_label=QLabel("0 W"); self.power_label.setObjectName("powerValue")
        footer.addWidget(pcap); footer.addStretch(1); footer.addWidget(self.power_label); root.addLayout(footer)
    def _slider_qss(self, on: bool) -> str:
        sub, handle_bg, handle_border = (self.accent, "#ffffff", self.accent) if on else ("#2b3a54", "#7f92ad", "#2b3a54")
        return f"QSlider{{background:transparent;}} QSlider::groove:horizontal{{height:6px;background:#1c2a42;border-radius:3px;}} QSlider::sub-page:horizontal{{background:{sub};border-radius:3px;}} QSlider::add-page:horizontal{{background:#1c2a42;border-radius:3px;}} QSlider::handle:horizontal{{width:16px;height:16px;margin:-5px 0;border-radius:8px;background:{handle_bg};border:2px solid {handle_border};}}"
    def _on_toggle(self, checked): self.toggled.emit(self.device_id, checked)
    def _on_slider(self, value): self.level_changed.emit(self.device_id, float(value))
    def refresh(self, device: "Device", watts: float):
        on=device.on; set_prop(self,"on","true" if on else "false"); self.name_label.setText(device.name); self.status_label.setText(f"{device.room} · {'Đang bật' if on else 'Đang tắt'}"); self.toggle.setChecked(on)
        if self.kind=="light":
            intensity=clamp(device.level/100.0,0.0,1.0); self.icon_tile.set_state(on,intensity)
        elif self.kind=="fan":
            self.icon_tile.set_spin_speed(2.4+1.9*device.level); self.icon_tile.set_state(on, clamp(device.level/3.0,0.0,1.0))
        elif self.kind=="ac":
            self.icon_tile.set_spin_speed(0.7+max(0.0,26.0-device.level)*0.14); self.icon_tile.set_state(on,1.0)
        else:
            self.icon_tile.set_state(on,1.0)
        self._set_glow(self._glow_for(device))
        if self._frost is not None: self._frost.set_active(on)
        if self.slider is not None and self.value_label is not None:
            value=int(round(device.level))
            if self.slider.value()!=value:
                self.slider.blockSignals(True); self.slider.setValue(value); self.slider.blockSignals(False)
            self.slider.setEnabled(on)
            if self._slider_style_on!=on: self._slider_style_on=on; self.slider.setStyleSheet(self._slider_qss(on))
            self.value_label.setText(self._fmt.format(value)); self.value_label.setStyleSheet(f"color: {self.accent if on else '#71829c'};")
        self.power_label.setText(f"{watts:.1f} W" if 0<abs(watts-round(watts))>0.05 else f"{watts:.0f} W" if watts>0 else "0 W"); set_prop(self.power_label,"on","true" if on else "false")

def nice_scale(raw_max: float, lines: int = 4) -> Tuple[float, float]:
    target = max(raw_max, 10.0) * 1.04 / lines
    for step in (10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000):
        if step >= target: return float(step), float(step * lines)
    step = 1000.0 * math.ceil(target / 1000.0); return step, step * lines

class PowerChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent); self._target=[]; self._shown=[]; self._times=[]; self._accent=QColor("#4f8cff")
        self._hover_index=None; self._plot=QRectF(); self._pulse=0.0; self._last_tick=time.perf_counter()
        self.setMinimumHeight(170); self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding); self.setMouseTracking(True)
        self._timer=QTimer(self); self._timer.setInterval(33); self._timer.timeout.connect(self._advance); self._timer.start()
    def set_series(self, history):
        pts=list(history); self._target=[max(0.0,float(w)) for _,w in pts]; self._times=[t for t,_ in pts]
        if len(self._shown)!=len(self._target): self._shown=list(self._target)
        self.update()
    def _advance(self):
        now=time.perf_counter(); dt=max(0.001,min(0.1,now-self._last_tick)); self._last_tick=now; self._pulse=(self._pulse+dt/1.7)%1.0
        if len(self._shown)==len(self._target):
            k=1.0-math.exp(-dt/0.13)
            for i in range(len(self._shown)):
                diff=self._target[i]-self._shown[i]; self._shown[i]+=diff*k if abs(diff)>0.02 else diff
        self.update()
    def mouseMoveEvent(self, event):
        n=len(self._shown)
        if n>=2 and self._plot.width()>0 and self._plot.left()-6<=event.x()<=self._plot.right()+6:
            ratio=(event.x()-self._plot.left())/self._plot.width(); idx=max(0,min(n-1,int(round(ratio*(n-1)))))
            if idx!=self._hover_index: self._hover_index=idx; self.update(); return
        if self._hover_index is not None: self._hover_index=None; self.update()
    def leaveEvent(self, _):
        if self._hover_index is not None: self._hover_index=None; self.update()
    def paintEvent(self, _):
        p=QPainter(self); p.setRenderHint(QPainter.Antialiasing, True); w,h=self.width(),self.height()
        plot=QRectF(44,10,max(10.0,w-44-12),max(10.0,h-10-24)); self._plot=plot
        font=QFont("Segoe UI"); font.setPixelSize(11); p.setFont(font)
        values=self._shown; raw_max=max(values) if values else 0.0; step,y_max=nice_scale(raw_max)
        for i in range(5):
            y=plot.bottom()-plot.height()*i/4.0; pen=QPen(QColor("#1d2b42"),1)
            if i==0: pen.setColor(QColor("#2a3c58"))
            p.setPen(pen); p.drawLine(QPointF(plot.left(),y),QPointF(plot.right(),y)); p.setPen(QColor("#6c7f9b"))
            p.drawText(QRectF(0,y-8,plot.left()-8,16), Qt.AlignRight|Qt.AlignVCenter, f"{step*i:.0f}")
        if len(values)>=2:
            count=len(values); dx=plot.width()/(count-1); points=[QPointF(plot.left()+i*dx, plot.bottom()-(v/y_max)*plot.height()) for i,v in enumerate(values)]
            line=QPainterPath(); line.moveTo(points[0])
            for i in range(1,len(points)):
                p0,p1=points[i-1],points[i]; cdx=(p1.x()-p0.x())*0.45; line.cubicTo(p0.x()+cdx,p0.y(),p1.x()-cdx,p1.y(),p1.x(),p1.y())
            area=QPainterPath(line); area.lineTo(points[-1].x(),plot.bottom()); area.lineTo(points[0].x(),plot.bottom()); area.closeSubpath()
            grad=QLinearGradient(0,plot.top(),0,plot.bottom()); top=QColor(self._accent); top.setAlpha(96); bottom=QColor(self._accent); bottom.setAlpha(0)
            grad.setColorAt(0.0,top); grad.setColorAt(1.0,bottom); p.fillPath(area,grad)
            p.setPen(QPen(self._accent,2.2)); p.setBrush(Qt.NoBrush); p.drawPath(line)
            last=points[-1]; t=self._pulse; ripple=QColor(self._accent); ripple.setAlpha(int(115*(1.0-t))); p.setPen(QPen(ripple,1.6)); p.setBrush(Qt.NoBrush); p.drawEllipse(last,5.0+11.0*t,5.0+11.0*t)
            glow=QColor(self._accent); glow.setAlpha(70); p.setPen(Qt.NoPen); p.setBrush(glow); p.drawEllipse(last,8.5,8.5); p.setBrush(QColor("#ffffff")); p.drawEllipse(last,4.6,4.6); p.setBrush(self._accent); p.drawEllipse(last,2.8,2.8)
            if self._hover_index is not None and 0<=self._hover_index<len(points):
                hp=points[self._hover_index]; p.setPen(QPen(QColor("#43608c"),1,Qt.DashLine)); p.drawLine(QPointF(hp.x(),plot.top()),QPointF(hp.x(),plot.bottom()))
                p.setPen(Qt.NoPen); p.setBrush(QColor("#ffffff")); p.drawEllipse(hp,4.4,4.4); p.setBrush(self._accent); p.drawEllipse(hp,2.8,2.8)
                val=self._target[self._hover_index] if self._hover_index < len(self._target) else 0.0; stamp=self._times[self._hover_index].strftime("%H:%M:%S") if self._hover_index < len(self._times) else ""
                tip=f"{val:.0f} W  ·  {stamp}"; fm=p.fontMetrics(); tw=fm.horizontalAdvance(tip)+18; th=28; tx=max(plot.left(), min(plot.right()-tw, hp.x()-tw/2)); ty=plot.top()+6
                p.setPen(QPen(QColor("#36507a"),1)); p.setBrush(QColor("#101a2d")); p.drawRoundedRect(QRectF(tx,ty,tw,th),6,6); p.setPen(QColor("#eaf1fb")); p.drawText(QRectF(tx,ty,tw,th), Qt.AlignCenter, tip)
        p.setPen(QColor("#6c7f9b")); start_txt=self._times[0].strftime("%H:%M:%S") if self._times else "--:--:--"
        p.drawText(QRectF(plot.left(),plot.bottom()+6,90,16), Qt.AlignLeft|Qt.AlignVCenter, start_txt)
        p.drawText(QRectF(plot.right()-80,plot.bottom()+6,80,16), Qt.AlignRight|Qt.AlignVCenter, "Bây giờ")

class DonutChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent); self._items=[]; self._targets=[]; self._shown=[]; self.setMinimumHeight(150); self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self._timer=QTimer(self); self._timer.setInterval(33); self._timer.timeout.connect(self._step)
    def set_data(self, items: List[Tuple[str,float,QColor]], total: float = 0.0):
        items=list(items); same_shape=(len(items)==len(self._items) and [i[0] for i in items]==[i[0] for i in self._items])
        self._items=items; self._targets=[max(0.0,float(w)) for _,w,_ in items]
        if not same_shape: self._shown=[0.0]*len(items)
        if any(abs(s-t)>0.02 for s,t in zip(self._shown,self._targets)):
            if not self._timer.isActive(): self._timer.start()
        else: self._shown=list(self._targets)
        self.update()
    def _step(self):
        done=True
        for i in range(len(self._shown)):
            diff=self._targets[i]-self._shown[i]
            if abs(diff)>0.05: self._shown[i]+=diff*0.16; done=False
            else: self._shown[i]=self._targets[i]
        self.update()
        if done: self._timer.stop()
    def _shown_values(self): return self._shown if len(self._shown)==len(self._items) else [0.0]*len(self._items)
    def paintEvent(self, _):
        p=QPainter(self); p.setRenderHint(QPainter.Antialiasing, True); w,h=self.width(),self.height()
        d=max(96.0,min(h-8.0,w*0.42,176.0)); cx=8.0+d/2.0; cy=h/2.0; ring=max(12.0,d*0.125); rect=QRectF(cx-d/2.0+ring/2.0, cy-d/2.0+ring/2.0, d-ring, d-ring)
        p.setPen(QPen(QColor("#1b2940"), ring)); p.setBrush(Qt.NoBrush); p.drawEllipse(rect)
        positive=[(it[0],shown,it[2]) for it,shown in zip(self._items,self._shown_values()) if shown>0.01]; total=sum(watts for _,watts,_ in positive)
        if total>0:
            gap=3.0 if len(positive)>1 else 0.0; offset=0.0
            for _label, watts, color in positive:
                span=360.0*watts/total; begin,arc_span=(offset,span) if span<=gap*2.0 else (offset+gap/2.0,span-gap)
                pen=QPen(color,ring); pen.setCapStyle(Qt.FlatCap); p.setPen(pen); p.setBrush(Qt.NoBrush); p.drawArc(rect,int((90.0-begin)*16),int(-arc_span*16)); offset+=span
        center_w=d*0.8; vf=QFont("Segoe UI"); vf.setPixelSize(22); vf.setBold(True); p.setFont(vf); p.setPen(QColor("#f5f8fd")); p.drawText(QRectF(cx-center_w/2.0,cy-21,center_w,28), Qt.AlignCenter, f"{total:.0f} W")
        sf=QFont("Segoe UI"); sf.setPixelSize(11); p.setFont(sf); p.setPen(QColor("#7d8fa8")); p.drawText(QRectF(cx-center_w/2.0,cy+8,center_w,16), Qt.AlignCenter, "tổng công suất")
        legend_x=cx+d/2.0+24.0; row_h=32.0; count=len(self._items); y0=cy-(count*row_h)/2.0
        label_font=QFont("Segoe UI"); label_font.setPixelSize(12); value_font=QFont("Segoe UI"); value_font.setPixelSize(12); value_font.setBold(True); value_left=w-82.0
        for i,(it,watts) in enumerate(zip(self._items,self._shown_values())):
            label,_,color=it; y=y0+i*row_h; center_y=y+row_h/2.0; active=watts>0.5
            p.setPen(Qt.NoPen); p.setBrush(color if active else QColor("#33455f")); p.drawEllipse(QPointF(legend_x+4.0,center_y),4.5,4.5)
            p.setFont(label_font); p.setPen(QColor("#c7d4e8") if active else QColor("#6f819b")); p.drawText(QRectF(legend_x+16.0,center_y-10,max(20.0,value_left-(legend_x+16.0)-6.0),20), Qt.AlignLeft|Qt.AlignVCenter, label)
            p.setFont(value_font); p.setPen(QColor("#f1f6fd") if active else QColor("#6f819b")); p.drawText(QRectF(value_left,center_y-10,78,20), Qt.AlignRight|Qt.AlignVCenter, f"{watts:.0f} W")

@dataclass
class Device:
    device_id: str; name: str; kind: str; room: str; rated_watts: float = 0.0; on: bool = False; level: float = 50.0

def default_devices() -> List[Device]:
    return [Device("light_living","Đèn trần","light","Phòng khách",12.0,on=True,level=80.0),
            Device("fan_ceiling","Quạt trần","fan","Phòng khách",16.0,on=True,level=2.0),
            Device("ac_bed","Điều hòa","ac","Phòng ngủ",on=True,level=26.0),
            Device("tv_living","TV","tv","Phòng khách",85.0,on=False)]

SCENES: Dict[str, Dict[str, Tuple[bool, Optional[float]]]] = {
    "Buổi tối": {"light_living": (True, 70.0), "fan_ceiling": (True, 1.0), "ac_bed": (True, 26.0), "tv_living": (False, None)},
    "Xem phim": {"light_living": (True, 25.0), "fan_ceiling": (True, 1.0), "ac_bed": (True, 25.0), "tv_living": (True, None)},
    "Đi ngủ": {"light_living": (False, 0.0), "fan_ceiling": (True, 1.0), "ac_bed": (True, 26.0), "tv_living": (False, None)},
    "Tất cả tắt": {"light_living": (False, 0.0), "fan_ceiling": (False, 1.0), "ac_bed": (False, 26.0), "tv_living": (False, None)},
}

class HomeModel(QObject):
    updated = pyqtSignal(); TICK_MS=2000; HISTORY_LEN=45
    def __init__(self, parent=None):
        super().__init__(parent); self.devices=default_devices(); self._by_id={d.device_id:d for d in self.devices}
        self.temperature=27.4; self.humidity=58.0; self.history=deque(maxlen=self.HISTORY_LEN); self._last_tick=datetime.now(); self._seed_history()
        self._timer=QTimer(self); self._timer.setInterval(self.TICK_MS); self._timer.timeout.connect(self._tick); self._timer.start()
    def _seed_history(self):
        now=datetime.now(); value=self.total_watts()
        for i in range(self.HISTORY_LEN-1,-1,-1): self.history.append((now-timedelta(milliseconds=self.TICK_MS*i), max(0.0, value+random.uniform(-3.0,3.0))))
    def device(self, device_id: str) -> Device: return self._by_id[device_id]
    def watts(self, device: Device) -> float:
        if not device.on: return 0.0
        if device.kind=="light": return device.rated_watts*(device.level/100.0)
        if device.kind=="fan": return 16.0*device.level
        if device.kind=="ac": return 320.0+max(0.0,26.0-device.level)*50.0
        if device.kind=="tv": return 85.0
        return device.rated_watts
    def total_watts(self) -> float: return sum(self.watts(d) for d in self.devices)
    def room_watts(self) -> List[Tuple[str,float,QColor]]:
        return [(room, sum(self.watts(d) for d in self.devices if d.room==room), QColor(ROOM_COLORS[room])) for room in ROOM_ORDER if room!="Tất cả"]
    def _clamp_level(self, device: Device, level: float) -> float:
        lo,hi=LEVEL_RANGES.get(device.kind,(0.0,100.0)); return clamp(float(level),lo,hi)
    def set_power(self, device_id: str, on: bool) -> None:
        d=self.device(device_id); on=bool(on)
        if d.on==on: return
        d.on=on; self.updated.emit()
    def set_level(self, device_id: str, level: float) -> None:
        d=self.device(device_id); level=self._clamp_level(d,level)
        if abs(d.level-level)<1e-6: return
        d.level=level; self.updated.emit()
    def apply_scene(self, name: str) -> None:
        scene=SCENES.get(name)
        if not scene: return
        for did,(on,level) in scene.items():
            d=self._by_id.get(did)
            if not d: continue
            d.on=bool(on)
            if level is not None: d.level=self._clamp_level(d,level)
        self.updated.emit()
    def _tick(self) -> None:
        now=datetime.now(); dt=max(0.5,min(10.0,(now-self._last_tick).total_seconds())); self._last_tick=now
        cooling=heating=drying=humid=0.0
        for d in self.devices:
            if not d.on: continue
            if d.kind=="ac": cooling += 0.95+max(0.0,26.0-d.level)*0.08; drying+=0.32
            elif d.kind=="fan": cooling += 0.10*d.level
            elif d.kind=="light": heating += 0.018*d.level
            elif d.kind=="tv": heating += 0.08
        if self.humidity<48.0: humid=0.07
        temp_target=27.4+heating-cooling; self.temperature=clamp(self.temperature+(temp_target-self.temperature)*min(1.0,dt*0.09)+random.uniform(-0.05,0.05),20.0,34.0)
        hum_target=58.0-drying+humid; self.humidity=clamp(self.humidity+(hum_target-self.humidity)*min(1.0,dt*0.06)+random.uniform(-0.3,0.3),35.0,78.0)
        self.history.append((now, self.total_watts()+random.uniform(-1.2,1.2))); self.updated.emit()

STUDENT_NAME = "Lương Thanh Sơn"
STUDENT_ID = "24119185"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("Nhà Thông Minh"); self.setWindowIcon(make_app_icon())
        self.model=HomeModel(self); self.cards: Dict[str, DeviceCard]={}; self.current_room="Tất cả"
        self.resize(1280,820); self.setMinimumSize(980,620); self._place_window(); self._build_ui()
        self.model.updated.connect(self._refresh_all); self._refresh_all()
        self._clock_timer=QTimer(self); self._clock_timer.setInterval(1000); self._clock_timer.timeout.connect(self._refresh_clock); self._clock_timer.start(); self._refresh_clock()
        self._shown_once=False; self.setWindowOpacity(0.0); self._fade=QPropertyAnimation(self,b"windowOpacity",self); self._fade.setDuration(420); self._fade.setStartValue(0.0); self._fade.setEndValue(1.0); self._fade.setEasingCurve(QEasingCurve.OutCubic)
    def showEvent(self, e):
        super().showEvent(e)
        if not self._shown_once: self._shown_once=True; self._fade.start()
    def _place_window(self):
        screen=QApplication.primaryScreen()
        if not screen: return
        avail=screen.availableGeometry(); w=max(980,min(1280,avail.width()-60)); h=max(620,min(820,avail.height()-70)); self.resize(w,h); self.move(avail.x()+max(0,(avail.width()-w)//2), avail.y()+max(0,(avail.height()-h)//2))
    def _build_ui(self):
        sys.modules.setdefault("widgets", sys.modules[__name__])
        ui_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "mainwindow.ui")
        uic.loadUi(ui_path, self)
        self.studentName.setText(STUDENT_NAME)
        self.studentId.setText(f"MSSV: {STUDENT_ID}")
        self.setWindowTitle(f"{self.appTitle.text()} — {STUDENT_NAME} · {self.studentId.text()}")
        if hasattr(self,"scrollArea"): self.scrollArea.viewport().setStyleSheet("background-color: #0a0f1c;")
        if hasattr(self,"scrollContent"):
            self._backdrop=Backdrop(self.scrollContent); self._backdrop.lower(); self._backdrop.setGeometry(self.scrollContent.rect())
            _old_resize=self.scrollContent.resizeEvent
            def _sync(ev,_old=_old_resize): _old(ev); self._backdrop.setGeometry(self.scrollContent.rect())
            self.scrollContent.resizeEvent=_sync
        for name in ("headerRow","titleBox","clockBox","kpiRow","bodyRow","leftColumn","rightColumn","roomRow","sceneRow","gridHost","powerPanelHeader","donutPanelHeader","kpiTempTexts","kpiHumidityTexts","kpiPowerTexts","kpiDevicesTexts"):
            w=getattr(self,name,None)
            if w is not None: w.setStyleSheet("background: transparent;"); w.setAttribute(Qt.WA_StyledBackground, True)
        self.kpi_temp=KpiDisplay(self.kpiTemp,self.kpiTempValue,self.kpiTempSub,self); self.kpi_humidity=KpiDisplay(self.kpiHumidity,self.kpiHumidityValue,self.kpiHumiditySub,self)
        self.kpi_power=KpiDisplay(self.kpiPower,self.kpiPowerValue,self.kpiPowerSub,self); self.kpi_devices=KpiDisplay(self.kpiDevices,self.kpiDevicesValue,self.kpiDevicesSub,self)
        self.kpiTempIcon.configure("thermometer","#fb923c",True,40); self.kpiHumidityIcon.configure("droplet","#38bdf8",True,40); self.kpiPowerIcon.configure("bolt","#2dd4bf",True,40); self.kpiDevicesIcon.configure("home","#a78bfa",True,40)
        self.room_group=QButtonGroup(self); self.room_group.setExclusive(True); self.room_chips={}
        for obj,room in {"roomChip_all":"Tất cả","roomChip_living":"Phòng khách","roomChip_bed":"Phòng ngủ"}.items():
            chip=getattr(self,obj); self.room_group.addButton(chip); self.room_chips[room]=chip; chip.clicked.connect(lambda _c=False,r=room:self._set_room(r))
        self.room_chips["Tất cả"].setChecked(True)
        self._note_effect=QGraphicsOpacityEffect(self.sceneNote); self._note_effect.setOpacity(0.0); self.sceneNote.setGraphicsEffect(self._note_effect)
        self._note_anim=QPropertyAnimation(self._note_effect,b"opacity",self); self._note_anim.setDuration(300); self._note_anim.setEasingCurve(QEasingCurve.OutCubic)
        for obj,name in {"sceneBtn_evening":"Buổi tối","sceneBtn_movie":"Xem phim","sceneBtn_sleep":"Đi ngủ","sceneBtn_alloff":"Tất cả tắt"}.items():
            getattr(self,obj).clicked.connect(lambda _c=False,n=name:self._on_scene(n))
        self.scene_note=self.sceneNote; self.clock_time=self.clockTime; self.clock_date=self.clockDate
        for device in self.model.devices:
            card=self.findChild(DeviceCard, f"card_{device.device_id}")
            if card is None: continue
            card.init_device(device); card.toggled.connect(self.model.set_power); card.level_changed.connect(self.model.set_level); self.cards[device.device_id]=card
        self.grid=self.deviceGrid; self.grid_host=self.gridHost; self.power_chart=self.powerChart; self.donut_chart=self.donutChart
        self._rebuild_grid()
    def _set_room(self, room: str):
        self.current_room=room; chip=self.room_chips.get(room)
        if chip is not None and not chip.isChecked(): chip.setChecked(True)
        self._rebuild_grid()
    def _rebuild_grid(self):
        while self.grid.count(): self.grid.takeAt(0)
        for c in self.cards.values(): c.hide()
        visible=[d for d in self.model.devices if self.current_room in ("Tất cả", d.room)]
        rows=max(1,(len(visible)+1)//2)
        for row in range(3): self.grid.setRowStretch(row, 1 if row < rows else 0)
        for i,d in enumerate(visible): card=self.cards[d.device_id]; self.grid.addWidget(card,i//2,i%2); card.show()
    def _on_scene(self, name: str):
        self.model.apply_scene(name); self._note_anim.stop(); self.scene_note.setText(f"Đã áp dụng · {name}")
        self._note_effect.setOpacity(0.0); self._note_anim.setStartValue(0.0); self._note_anim.setEndValue(1.0); self._note_anim.start()
    def _refresh_all(self):
        for d in self.model.devices:
            c=self.cards.get(d.device_id)
            if c is not None: c.refresh(d, self.model.watts(d))
        total=self.model.total_watts(); on_count=sum(1 for d in self.model.devices if d.on); n=len(self.model.devices)
        self.kpi_temp.set_value(self.model.temperature, "{:.1f}°C")
        self.kpi_humidity.set_value(self.model.humidity, "{:.0f}%", "Không khí dễ chịu" if 50<=self.model.humidity<=65 else ("Không khí hơi khô" if self.model.humidity<50 else "Không khí hơi ẩm"))
        self.kpi_power.set_value(total, "{:.0f} W"); self.kpi_devices.set_value(float(on_count), "{:.0f}/"+str(n), f"trên {n} thiết bị")
        self.power_chart.set_series(self.model.history); self.donut_chart.set_data(self.model.room_watts(), total)
    def _refresh_clock(self):
        now=datetime.now(); self.clock_time.setText(now.strftime("%H:%M:%S")); self.clock_date.setText(f"{WEEKDAYS[now.weekday()]}, {now.strftime('%d/%m/%Y')}")

def make_app_icon() -> QIcon:
    pm=QPixmap(64,64); pm.fill(Qt.transparent); p=QPainter(pm); p.setRenderHint(QPainter.Antialiasing, True)
    g=QLinearGradient(0,0,64,64); g.setColorAt(0.0,QColor("#4f7dff")); g.setColorAt(1.0,QColor("#8b5cf6")); p.setPen(Qt.NoPen); p.setBrush(g); p.drawRoundedRect(QRectF(2,2,60,60),15,15)
    draw_icon(p,QRectF(16,16,32,32),"home",QColor("#ffffff")); p.end(); return QIcon(pm)

STYLESHEET = """
* { font-family: "Segoe UI", "Arial", sans-serif; font-size: 13px; color: #d7e1f0; }
QMainWindow, QScrollArea { background-color: #0a0f1c; border: none; }
QLabel { background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #24344e; border-radius: 4px; min-height: 32px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical, QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { height: 0; background: transparent; }
QLabel#appTitle { font-size: 22px; font-weight: 700; color: #f5f8fd; }
QLabel#appSubtitle, QLabel#clockDate { font-size: 12px; color: #8496b0; }
QLabel#clockTime { font-size: 25px; font-weight: 700; color: #f5f8fd; }
QLabel#liveLabel { font-size: 11px; font-weight: 600; color: #62e0b2; }
QLabel#sceneNote { font-size: 11px; font-weight: 700; color: #8fb4ff; }
QFrame#kpiTemp, QFrame#kpiHumidity, QFrame#kpiPower, QFrame#kpiDevices { background-color: rgba(17,26,43,226); border: 1px solid #1d2a40; border-radius: 14px; }
QLabel#kpiTempCaption, QLabel#kpiHumidityCaption, QLabel#kpiPowerCaption, QLabel#kpiDevicesCaption { font-size: 12px; font-weight: 600; color: #8fa1ba; }
QLabel#kpiTempValue, QLabel#kpiHumidityValue, QLabel#kpiPowerValue, QLabel#kpiDevicesValue { font-size: 24px; font-weight: 700; color: #f5f8fd; }
QLabel#kpiTempSub, QLabel#kpiHumiditySub, QLabel#kpiPowerSub, QLabel#kpiDevicesSub { font-size: 11px; color: #667891; }
QFrame#powerPanel, QFrame#donutPanel { background-color: rgba(17,26,43,226); border: 1px solid #1d2a40; border-radius: 16px; }
QLabel#powerPanelTitle, QLabel#donutPanelTitle { font-size: 15px; font-weight: 700; color: #f1f6fd; }
QLabel#powerPanelHint, QLabel#donutPanelHint { font-size: 11px; color: #6c7c93; }
QLabel#roomToolLabel, QLabel#sceneToolLabel { font-size: 10px; font-weight: 700; color: #6c7c93; }
QPushButton#roomChip_all, QPushButton#roomChip_living, QPushButton#roomChip_bed { background: transparent; border: 1px solid #22314a; border-radius: 15px; padding: 0 14px; color: #93a4bd; font-size: 12px; font-weight: 600; }
QPushButton#roomChip_all:checked, QPushButton#roomChip_living:checked, QPushButton#roomChip_bed:checked { background: #1b2f55; border-color: #4373d1; color: #dbe8ff; }
QPushButton#sceneBtn_evening, QPushButton#sceneBtn_movie, QPushButton#sceneBtn_sleep, QPushButton#sceneBtn_alloff { background: #151f33; border: 1px solid #24344f; border-radius: 15px; padding: 0 14px; color: #b7c6dc; font-size: 12px; font-weight: 600; }
QPushButton#sceneBtn_evening:hover, QPushButton#sceneBtn_movie:hover, QPushButton#sceneBtn_sleep:hover, QPushButton#sceneBtn_alloff:hover { background: #1c2a45; border-color: #3a5484; color: #ffffff; }
QFrame#deviceCard { background-color: rgba(15,23,39,226); border: 1px solid #1d2a40; border-radius: 16px; }
QFrame#deviceCard[on="true"] { background-color: rgba(19,33,60,236); border-color: #2d4977; }
QLabel#deviceName { font-size: 15px; font-weight: 700; color: #f1f6fd; }
QLabel#deviceStatus, QLabel#controlCaption, QLabel#powerCaption { font-size: 12px; color: #8496b0; }
QLabel#controlValue, QLabel#powerValue { font-size: 12px; font-weight: 700; color: #e8f0fb; }
QLabel#powerValue[on="false"] { color: #64758e; }
QFrame#cardDivider { background-color: #1c2a41; border: none; max-height: 1px; }
QWidget#headerRow, QWidget#titleBox, QWidget#clockBox, QWidget#kpiRow, QWidget#bodyRow, QWidget#leftColumn, QWidget#rightColumn, QWidget#roomRow, QWidget#sceneRow, QWidget#gridHost, QWidget#powerPanelHeader, QWidget#donutPanelHeader, QWidget#kpiTempTexts, QWidget#kpiHumidityTexts, QWidget#kpiPowerTexts, QWidget#kpiDevicesTexts { background: transparent; }
"""

def main() -> int:
    if hasattr(Qt, "AA_EnableHighDpiScaling"):
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True); QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv); app.setStyle("Fusion"); app.setStyleSheet(STYLESHEET)
    window = MainWindow(); window.show()
    if "--smoke" in sys.argv:
        QTimer.singleShot(300, lambda: window.model.apply_scene("Xem phim"))
        QTimer.singleShot(1200, lambda: window.model.set_power("tv_living", False))
        QTimer.singleShot(1500, lambda: window._set_room("Phòng ngủ"))
        QTimer.singleShot(2200, lambda: window._set_room("Tất cả"))
        QTimer.singleShot(2800, lambda: window.model.set_level("light_living", 75))
        QTimer.singleShot(3200, lambda: window.model.apply_scene("Tất cả tắt"))
        QTimer.singleShot(5200, app.quit)
    code = app.exec_()
    if "--smoke" in sys.argv:
        m = window.model; print(f"SMOKE_OK on={sum(1 for d in m.devices if d.on)} total_w={m.total_watts():.0f} hist={len(m.history)}")
    return code

if __name__ == "__main__":
    sys.exit(main())
