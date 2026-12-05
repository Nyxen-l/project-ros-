"""Original procedural PyQt6 character artwork for the ROSE HUD."""
from __future__ import annotations
import math
import time
from rose.character.character_controller import CharacterController
from rose.character.character_states import CharacterState
from rose.character.config import CharacterConfig

try:
    from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
    from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
    from PyQt6.QtWidgets import QWidget
except ImportError as exc:  # optional desktop dependency
    _QT_IMPORT_ERROR = exc
    QT_AVAILABLE = False
    class RoseCharacterWidget:
        def __init__(self, *args, **kwargs):
            raise RuntimeError('Install the desktop extra with: python -m pip install -e ".[desktop]"') from _QT_IMPORT_ERROR
else:
    QT_AVAILABLE = True

    class RoseCharacterWidget(QWidget):
        """Animated vector bust driven by ROSE's real backend state controller."""
        def __init__(self, controller: CharacterController, config: CharacterConfig | None = None, parent=None):
            super().__init__(parent)
            self.controller = controller
            self.config = config or CharacterConfig()
            self.started = time.monotonic()
            self.gaze_x = self.gaze_y = 0.0
            self.setMinimumSize(270, 350)
            self.setMouseTracking(True)
            self._timer = QTimer(self)
            self._timer.timeout.connect(self.update)
            self._timer.start({"low": 50, "medium": 33, "high": 16}[self.config.quality])

        def mouseMoveEvent(self, event):
            intensity = self.config.animation_intensity
            self.gaze_x = max(-1, min(1, (event.position().x() / max(1, self.width()) - .5) * 1.4)) * intensity
            self.gaze_y = max(-1, min(1, (event.position().y() / max(1, self.height()) - .5) * .8)) * intensity
            self.update()

        def leaveEvent(self, event):
            self.gaze_x = self.gaze_y = 0.0
            super().leaveEvent(event)

        @staticmethod
        def pen(color, width=1.0):
            result = QPen(QColor(color), width)
            result.setCapStyle(Qt.PenCapStyle.RoundCap)
            result.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            return result

        def eye(self, p, x, y, openness, gx, gy, closed=False):
            p.save()
            p.translate(x, y)
            if closed or openness < .12:
                p.setPen(self.pen("#442c3c", 3))
                p.drawArc(QRectF(-15, -3, 30, 13), 205 * 16, 130 * 16)
                p.restore()
                return
            h = max(2, 15 * openness)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#fff4ed"))
            p.drawEllipse(QRectF(-15, -h / 2, 30, h))
            p.setBrush(QColor("#277d91"))
            p.drawEllipse(QRectF(-6 + gx * 2, -5 * openness + gy, 12, 10 * openness))
            p.setBrush(QColor("#111827"))
            p.drawEllipse(QRectF(-3 + gx * 2, -5 * openness + gy, 6, 10 * openness))
            p.setBrush(QColor("#ffffff"))
            p.drawEllipse(QRectF(-2 + gx * 2, -5 + gy, 3.5, 3.5))
            p.setPen(self.pen("#42283a", 2.4))
            p.drawArc(QRectF(-16, -h / 2 - 2, 32, h + 5), 0, 180 * 16)
            p.restore()

        def paintEvent(self, event):
            if not self.config.enabled:
                return
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            p.fillRect(self.rect(), QColor("#090c17"))
            scale = min(self.width() / 380, self.height() / 470) * self.config.size
            scale = min(scale, self.width() / 300, self.height() / 370)
            p.translate(self.width() / 2, self.height() / 2)
            p.scale(scale, scale)
            t = time.monotonic() - self.started
            intensity = self.config.animation_intensity
            breath = math.sin(t * 1.55) * 2.5 * intensity
            state = self.controller.state

            glow = QColor("#2c9db8" if state is CharacterState.LISTENING else "#c52d53")
            glow.setAlpha(34)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(glow)
            p.drawEllipse(QRectF(-172, -174, 344, 344))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(48, 150, 178, 70), 1.2))
            p.drawEllipse(QRectF(-164, -166, 328, 328))
            p.setPen(QPen(QColor(202, 48, 84, 55), 1))
            p.drawEllipse(QRectF(-148, -150, 296, 296))

            # Long hair silhouette.
            hair = QPainterPath()
            hair.moveTo(-83, -126)
            hair.cubicTo(-145, -118, -151, -28, -133, 87)
            hair.cubicTo(-125, 142, -105, 179, -78, 195)
            hair.lineTo(83, 195)
            hair.cubicTo(119, 160, 139, 102, 132, 23)
            hair.cubicTo(149, -67, 117, -133, 54, -143)
            hair.closeSubpath()
            hg = QLinearGradient(-130, -120, 130, 170)
            hg.setColorAt(0, QColor("#101321"))
            hg.setColorAt(.52, QColor("#34203b"))
            hg.setColorAt(1, QColor("#090d1a"))
            p.setPen(self.pen("#172438", 2))
            p.setBrush(hg)
            p.drawPath(hair)

            # Jacket and shoulders breathe subtly.
            p.save()
            p.translate(0, breath)
            body = QPainterPath()
            body.moveTo(-148, 212)
            body.cubicTo(-140, 130, -91, 91, -42, 84)
            body.lineTo(42, 84)
            body.cubicTo(100, 92, 140, 143, 148, 212)
            body.closeSubpath()
            bg = QLinearGradient(-130, 80, 120, 220)
            bg.setColorAt(0, QColor("#20283c"))
            bg.setColorAt(.55, QColor("#111827"))
            bg.setColorAt(1, QColor("#080d19"))
            p.setPen(self.pen("#34435d", 2))
            p.setBrush(bg)
            p.drawPath(body)
            jacket = QPainterPath()
            jacket.moveTo(-92, 105)
            jacket.lineTo(-42, 86)
            jacket.lineTo(0, 136)
            jacket.lineTo(42, 86)
            jacket.lineTo(92, 105)
            jacket.lineTo(64, 212)
            jacket.lineTo(-64, 212)
            jacket.closeSubpath()
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#161d30"))
            p.drawPath(jacket)
            p.setPen(self.pen("#bd345b", 3))
            p.drawLine(QPointF(-43, 101), QPointF(-17, 205))
            p.drawLine(QPointF(43, 101), QPointF(17, 205))
            p.setPen(self.pen("#36b6cf", 2))
            p.drawLine(QPointF(-103, 151), QPointF(-89, 190))
            p.drawLine(QPointF(103, 151), QPointF(89, 190))
            p.restore()

            # Neck and face.
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#e9b9ad"))
            p.drawRoundedRect(QRectF(-22, 38 + breath, 44, 67), 16, 16)
            fg = QLinearGradient(-70, -100, 72, 54)
            fg.setColorAt(0, QColor("#ffe0d2"))
            fg.setColorAt(1, QColor("#d99b9c"))
            p.setBrush(fg)
            p.setPen(self.pen("#9b6470", 1.2))
            p.drawEllipse(QRectF(-66, -124 + breath, 132, 174))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#e5b0a7"))
            p.drawEllipse(QRectF(-76, -58 + breath, 19, 30))
            p.drawEllipse(QRectF(57, -58 + breath, 19, 30))

            # Hair crown, fringe and signature crimson/blue streaks.
            crown = QPainterPath()
            crown.moveTo(-78, -55 + breath)
            crown.cubicTo(-104, -153 + breath, -35, -177 + breath, 18, -157 + breath)
            crown.cubicTo(95, -163 + breath, 104, -91 + breath, 77, -34 + breath)
            crown.cubicTo(67, -85 + breath, 48, -104 + breath, 27, -110 + breath)
            crown.cubicTo(8, -66 + breath, -17, -66 + breath, -34, -104 + breath)
            crown.cubicTo(-47, -78 + breath, -61, -65 + breath, -78, -55 + breath)
            crown.closeSubpath()
            cg = QLinearGradient(-90, -165, 100, -30)
            cg.setColorAt(0, QColor("#111525"))
            cg.setColorAt(.55, QColor("#3b213e"))
            cg.setColorAt(1, QColor("#171b30"))
            p.setPen(self.pen("#141b2c", 2))
            p.setBrush(cg)
            p.drawPath(crown)
            p.setPen(self.pen("#c43b62", 4))
            p.drawLine(QPointF(-53, -128 + breath), QPointF(-69, -76 + breath))
            p.setPen(self.pen("#3ab5d1", 3))
            p.drawLine(QPointF(46, -145 + breath), QPointF(63, -87 + breath))

            # Natural blink timing; state-driven eye direction.
            phase = (t + 1.4) % 4.4
            blink = max(.06, abs(phase - .095) / .095) if phase < .19 else 1.0
            if state is CharacterState.SLEEPING:
                blink = .02
            gx, gy = self.gaze_x * 3, self.gaze_y * 2
            if state is CharacterState.THINKING:
                gx += 5
                gy -= 2
            elif state is CharacterState.LISTENING:
                gy -= 1
            p.setPen(self.pen("#4a2c3c", 2.5))
            lift = -4 if state is CharacterState.CONFUSED else 0
            p.drawLine(QPointF(-48, -80 + lift + breath), QPointF(-20, -83 + breath))
            p.drawLine(QPointF(20, -83 + breath), QPointF(48, -80 - lift + breath))
            self.eye(p, -33, -55 + breath, blink, gx, gy, state is CharacterState.SLEEPING)
            self.eye(p, 33, -55 + breath, blink, gx, gy, state is CharacterState.SLEEPING)

            # Mouth opens only when the TTS pipeline supplies real amplitude.
            p.setPen(self.pen("#b77c7d", 1.6))
            p.drawLine(QPointF(0, -37 + breath), QPointF(-3, -27 + breath))
            mouth = self.controller.voice.mouth_open if self.config.voice_sync else 0.0
            p.setPen(self.pen("#873d56", 2.2))
            if state is CharacterState.HAPPY:
                smile = QPainterPath()
                smile.moveTo(-16, -3 + breath)
                smile.quadTo(0, 14 + breath, 16, -3 + breath)
                p.drawPath(smile)
            elif state is CharacterState.SLEEPING:
                p.drawLine(QPointF(-9, -1 + breath), QPointF(9, -1 + breath))
            elif state is CharacterState.ERROR:
                worried = QPainterPath()
                worried.moveTo(-12, 4 + breath)
                worried.quadTo(0, -5 + breath, 12, 4 + breath)
                p.drawPath(worried)
            elif mouth > .035:
                p.setBrush(QColor("#64243e"))
                p.drawEllipse(QRectF(-7, -5 + breath, 14, 5 + min(1, mouth) * 13))
            else:
                p.drawLine(QPointF(-11, -1 + breath), QPointF(11, -1 + breath))

            p.setPen(Qt.PenStyle.NoPen)
            blush = QColor("#e77e8e")
            blush.setAlpha(65)
            p.setBrush(blush)
            p.drawEllipse(QRectF(-57, -17 + breath, 22, 9))
            p.drawEllipse(QRectF(35, -17 + breath, 22, 9))
            p.setBrush(QColor("#3ab5d1"))
            p.drawRoundedRect(QRectF(-82, -51 + breath, 9, 25), 4, 4)
            p.drawRoundedRect(QRectF(73, -51 + breath, 9, 25), 4, 4)

            if state is CharacterState.THINKING:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor("#49c6df"))
                for i in range(3):
                    pulse = .5 + .5 * math.sin(t * 3.2 + i * .8)
                    p.drawEllipse(QRectF(91 + i * 13, -119 - pulse * 8, 5 + pulse * 2, 5 + pulse * 2))
            elif state is CharacterState.LISTENING:
                p.setPen(QPen(QColor(64, 198, 222, 120), 2))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawArc(QRectF(-103, -103, 206, 206), 35 * 16, 105 * 16)
                p.drawArc(QRectF(-115, -115, 230, 230), 35 * 16, 105 * 16)

            p.setPen(QColor("#a8b8ce"))
            p.drawText(QRectF(-150, 224, 300, 24), Qt.AlignmentFlag.AlignCenter, f"ROSE  /  {state.value.upper()}")
            p.end()
