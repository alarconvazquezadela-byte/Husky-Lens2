import sys
import serial
import serial.tools.list_ports
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, 
                             QPushButton, QVBoxLayout, QHBoxLayout, QStackedWidget, 
                             QProgressBar, QFrame)

GESTOS_INFO = {
    1: {"nombre": "MANO ABIERTA", "emoji": "🖐️", "color": "#FF5722"},
    2: {"nombre": "PUÑO CERRADO", "emoji": "✊", "color": "#E91E63"},
    3: {"nombre": "SIGNO DE PAZ", "emoji": "✌️", "color": "#9C27B0"},
    4: {"nombre": "PISTOLA", "emoji": "👉", "color": "#3F51B5"},
    5: {"nombre": "MEDIO CORAZÓN", "emoji": "🫰", "color": "#00BCD4"}
}

class JuegoGestosUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Arcade Gestos - HuskyLens 2")
        self.setGeometry(100, 100, 1000, 700)

        self.setStyleSheet("""
            QMainWindow { background-color: #121212; }
            QLabel { color: #FFFFFF; font-family: 'Segoe UI', Arial, sans-serif; }
            QPushButton { font-family: 'Segoe UI', Arial, sans-serif; font-weight: bold; border-radius: 6px; border: none; }
            QPushButton:hover { opacity: 0.8; }
        """)

        self.serial_port = None
        self.init_serial()

        self.juego_activo = False
        self.puntos = 0
        self.aciertos = 0
        self.gesto_actual_id = 0
        self.tiempo_restante_reto = 10 
        self.tiempo_total_partida = 300 

        self.stacked_widget = QStackedWidget()
        self.setCentralWidget(self.stacked_widget)

        self.init_main_menu()
        self.init_game_screen()
        self.init_game_over_screen()

        self.serial_timer = QTimer()
        self.serial_timer.timeout.connect(self.procesar_puerto_serial)
        self.serial_timer.start(50)

        self.ui_timer = QTimer()
        self.ui_timer.timeout.connect(self.actualizar_cronometros_ui)
        self.ui_timer.start(1000)

    def init_serial(self):
        ports = list(serial.tools.list_ports.comports())
        for p in ports:
            if "Arduino" in p.description or "CH340" in p.description or "USB" in p.description:
                try:
                    self.serial_port = serial.Serial(p.device, 115200, timeout=0.01)
                    break
                except:
                    pass

    def init_main_menu(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)

        title = QLabel("🎮 HUSKYLENS GESTURE ARCADE 🎮")
        title.setFont(QFont("Arial", 26, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #00E676; letter-spacing: 2px; margin-bottom: 10px;")

        subtitle = QLabel("¡Pon a prueba tu velocidad y precisión!")
        subtitle.setFont(QFont("Arial", 14))
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: #B0BEC5; margin-bottom: 30px;")

        inst_frame = QFrame()
        inst_frame.setStyleSheet("background-color: #1E1E1E; border-radius: 12px; border: 2px solid #333;")
        inst_layout = QVBoxLayout(inst_frame)
        
        inst_text = QLabel(
            "<b>📜 REGLAS DEL RETO:</b><br><br>"
            "• Inicia con <b>10 segundos</b> para el primer reto.<br>"
            "• Con cada acierto, el tiempo <b>se reduce 2 segundos</b> (hasta mínimo 3s).<br>"
            "• Pausa exacta de <b>3 segundos de transición</b> entre reto y reto.<br>"
            "• <b>¡Un solo error termina el juego!</b><br>"
            "• Duración máxima: 5 minutos."
        )
        inst_text.setFont(QFont("Arial", 12))
        inst_text.setStyleSheet("color: #E0E0E0; line-height: 140%;")
        inst_layout.addWidget(inst_text)

        btn_layout = QHBoxLayout()
        btn_comenzar = QPushButton("▶ COMENZAR")
        btn_comenzar.setStyleSheet("background-color: #00E676; color: #000; font-size: 13px; padding: 10px 20px;")
        btn_comenzar.clicked.connect(lambda: self.enviar_comando(b'i'))

        btn_salir = QPushButton("✖ SALIR")
        btn_salir.setStyleSheet("background-color: #FF5252; color: #FFF; font-size: 13px; padding: 10px 20px;")
        btn_salir.clicked.connect(self.close)

        btn_layout.addWidget(btn_comenzar)
        btn_layout.addWidget(btn_salir)
        btn_layout.setAlignment(Qt.AlignCenter)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(inst_frame)
        layout.addSpacing(25)
        layout.addLayout(btn_layout)

        widget.setLayout(layout)
        self.stacked_widget.addWidget(widget)

    def init_game_screen(self):
        widget = QWidget()
        layout = QVBoxLayout()

        stats_layout = QHBoxLayout()
        self.lbl_puntuacion = QLabel("🏆 Puntos: 0")
        self.lbl_puntuacion.setFont(QFont("Arial", 14, QFont.Bold))
        self.lbl_puntuacion.setStyleSheet("color: #FFD700;")

        self.lbl_aciertos = QLabel("🎯 Aciertos: 0")
        self.lbl_aciertos.setFont(QFont("Arial", 14, QFont.Bold))
        self.lbl_aciertos.setStyleSheet("color: #00E676;")

        self.lbl_tiempo_partida = QLabel("⏳ Partida: 05:00")
        self.lbl_tiempo_partida.setFont(QFont("Arial", 14, QFont.Bold))
        self.lbl_tiempo_partida.setStyleSheet("color: #00B0FF;")

        stats_layout.addWidget(self.lbl_puntuacion)
        stats_layout.addWidget(self.lbl_aciertos)
        stats_layout.addWidget(self.lbl_tiempo_partida)

        center_layout = QVBoxLayout()
        center_layout.setAlignment(Qt.AlignCenter)

        lbl_titulo_reto = QLabel("HAZ EL SIGUIENTE GESTO:")
        lbl_titulo_reto.setFont(QFont("Arial", 16, QFont.Bold))
        lbl_titulo_reto.setAlignment(Qt.AlignCenter)
        lbl_titulo_reto.setStyleSheet("color: #9E9E9E;")

        self.card_gesto = QFrame()
        self.card_gesto.setStyleSheet("background-color: #1E1E1E; border-radius: 20px; border: 3px solid #00E676;")
        card_layout = QVBoxLayout(self.card_gesto)
        
        self.lbl_emoji_reto = QLabel("🖐️")
        self.lbl_emoji_reto.setFont(QFont("Arial", 70))
        self.lbl_emoji_reto.setAlignment(Qt.AlignCenter)

        self.lbl_texto_reto = QLabel("MANO ABIERTA")
        self.lbl_texto_reto.setFont(QFont("Arial", 24, QFont.Bold))
        self.lbl_texto_reto.setAlignment(Qt.AlignCenter)
        self.lbl_texto_reto.setStyleSheet("color: #FFFFFF;")

        card_layout.addWidget(self.lbl_emoji_reto)
        card_layout.addWidget(self.lbl_texto_reto)

        self.lbl_estado_camara = QLabel("Cámara detectando...")
        self.lbl_estado_camara.setFont(QFont("Arial", 12))
        self.lbl_estado_camara.setAlignment(Qt.AlignCenter)
        self.lbl_estado_camara.setStyleSheet("color: #B0BEC5;")

        self.progress_reto = QProgressBar()
        self.progress_reto.setMaximum(10)
        self.progress_reto.setValue(10)
        self.progress_reto.setStyleSheet("""
            QProgressBar { background-color: #2C2C2C; border-radius: 6px; height: 16px; text-align: center; color: white; font-weight: bold; }
            QProgressBar::chunk { background-color: #00E676; border-radius: 6px; }
        """)

        center_layout.addWidget(lbl_titulo_reto)
        center_layout.addSpacing(10)
        center_layout.addWidget(self.card_gesto)
        center_layout.addSpacing(10)
        center_layout.addWidget(self.lbl_estado_camara)
        center_layout.addSpacing(15)
        center_layout.addWidget(QLabel("Tiempo restante para este reto:"))
        center_layout.addWidget(self.progress_reto)

        controls_layout = QHBoxLayout()
        btn_reiniciar = QPushButton("🔄 REINICIAR")
        btn_reiniciar.setStyleSheet("background-color: #FF9800; color: #000; font-size: 11px; padding: 6px 14px;")
        btn_reiniciar.clicked.connect(lambda: self.enviar_comando(b'r'))

        btn_menu = QPushButton("🏠 MENÚ")
        btn_menu.setStyleSheet("background-color: #78909C; color: #FFF; font-size: 11px; padding: 6px 14px;")
        btn_menu.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(0))

        controls_layout.addWidget(btn_reiniciar)
        controls_layout.addWidget(btn_menu)
        controls_layout.setAlignment(Qt.AlignCenter)

        layout.addLayout(stats_layout)
        layout.addSpacing(10)
        layout.addLayout(center_layout)
        layout.addSpacing(15)
        layout.addLayout(controls_layout)

        widget.setLayout(layout)
        self.stacked_widget.addWidget(widget)

    def init_game_over_screen(self):
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)

        title = QLabel("⚡ PARTIDA FINALIZADA ⚡")
        title.setFont(QFont("Arial", 24, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #FF5252; margin-bottom: 10px;")

        self.lbl_motivo_fin = QLabel("Motivo: -")
        self.lbl_motivo_fin.setFont(QFont("Arial", 14))
        self.lbl_motivo_fin.setAlignment(Qt.AlignCenter)
        self.lbl_motivo_fin.setStyleSheet("color: #FFB74D; margin-bottom: 20px;")

        res_frame = QFrame()
        res_frame.setStyleSheet("background-color: #1E1E1E; border-radius: 12px; border: 2px solid #333;")
        res_layout = QVBoxLayout(res_frame)

        self.lbl_resultados_finales = QLabel()
        self.lbl_resultados_finales.setFont(QFont("Arial", 14))
        self.lbl_resultados_finales.setAlignment(Qt.AlignCenter)
        self.lbl_resultados_finales.setStyleSheet("color: #FFF; line-height: 160%;")
        res_layout.addWidget(self.lbl_resultados_finales)

        btn_layout = QHBoxLayout()
        btn_nuevamente = QPushButton("🔄 JUGAR DE NUEVO")
        btn_nuevamente.setStyleSheet("background-color: #00E676; color: #000; font-size: 12px; padding: 8px 16px;")
        btn_nuevamente.clicked.connect(lambda: self.enviar_comando(b'r'))

        btn_menu_ppal = QPushButton("🏠 IR AL MENÚ")
        btn_menu_ppal.setStyleSheet("background-color: #29B6F6; color: #000; font-size: 12px; padding: 8px 16px;")
        btn_menu_ppal.clicked.connect(lambda: self.stacked_widget.setCurrentIndex(0))

        btn_layout.addWidget(btn_nuevamente)
        btn_layout.addWidget(btn_menu_ppal)
        btn_layout.setAlignment(Qt.AlignCenter)

        layout.addWidget(title)
        layout.addWidget(self.lbl_motivo_fin)
        layout.addWidget(res_frame)
        layout.addSpacing(25)
        layout.addLayout(btn_layout)

        widget.setLayout(layout)
        self.stacked_widget.addWidget(widget)

    def enviar_comando(self, comando):
        if self.serial_port and self.serial_port.isOpen():
            self.serial_port.flushInput() 
            self.serial_port.write(comando)
            self.juego_activo = True
            self.puntos = 0
            self.aciertos = 0
            self.tiempo_total_partida = 300
            self.tiempo_restante_reto = 10 # Reiniciar valor base local
            self.stacked_widget.setCurrentIndex(1)

    def actualizar_interfaz_gesto(self, gesto_id):
        self.gesto_actual_id = gesto_id
        if gesto_id in GESTOS_INFO:
            info = GESTOS_INFO[gesto_id]
            self.lbl_emoji_reto.setText(info["emoji"])
            self.lbl_texto_reto.setText(info["nombre"])
            self.card_gesto.setStyleSheet(f"background-color: #1E1E1E; border-radius: 20px; border: 3px solid {info['color']};")

    def procesar_puerto_serial(self):
        if self.serial_port and self.serial_port.isOpen() and self.serial_port.in_waiting > 0:
            try:
                linea = self.serial_port.readline().decode('utf-8', errors='ignore').strip()
                if not linea:
                    return

                if "MANO ABIERTA" in linea:
                    self.actualizar_interfaz_gesto(1)
                elif "PUNO CERRADO" in linea:
                    self.actualizar_interfaz_gesto(2)
                elif "SIGNO DE PAZ" in linea:
                    self.actualizar_interfaz_gesto(3)
                elif "PISTOLA" in linea:
                    self.actualizar_interfaz_gesto(4)
                elif "MEDIO CORAZON" in linea:
                    self.actualizar_interfaz_gesto(5)

                # AQUÍ LEEMOS EL TIEMPO REAL EXACTO QUE MANDA EL ARDUINO
                elif "Tiempo disponible:" in linea:
                    partes = linea.split(":")
                    if len(partes) > 1:
                        seg = int(partes[1].replace("segundos", "").strip())
                        self.tiempo_restante_reto = seg
                        self.progress_reto.setMaximum(seg)
                        self.progress_reto.setValue(seg)

                elif linea.startswith("Puntuacion:") or linea.startswith("Puntos:"):
                    val = int(linea.split(":")[1].strip())
                    self.puntos = val
                    self.lbl_puntuacion.setText(f"🏆 Puntos: {self.puntos}")

                elif "CORRECTO!" in linea:
                    self.aciertos += 1
                    self.lbl_aciertos.setText(f"🎯 Aciertos: {self.aciertos}")
                    self.lbl_estado_camara.setText("¡CORRECTO! 3s de transición...")
                    self.lbl_estado_camara.setStyleSheet("color: #00E676; font-weight: bold;")

                elif "GESTO INCORRECTO!" in linea:
                    self.lbl_estado_camara.setText("¡Gesto incorrecto detectado!")
                    self.lbl_estado_camara.setStyleSheet("color: #FF5252; font-weight: bold;")

                elif "FIN DEL JUEGO" in linea or "Motivo:" in linea:
                    self.juego_activo = False
                    if "Motivo:" in linea:
                        motivo_texto = linea.split(":", 1)[1].strip()
                        self.lbl_motivo_fin.setText(f"Motivo del cierre: {motivo_texto}")
                    
                    resumen_html = (
                        f"📊 <b>Resumen de tu partida:</b><br><br>"
                        f"• <b>Puntuación Final:</b> <span style='color: #FFD700;'>{self.puntos} puntos</span><br>"
                        f"• <b>Aciertos Totales:</b> <span style='color: #00E676;'>{self.aciertos} aciertos</span>"
                    )
                    self.lbl_resultados_finales.setText(resumen_html)
                    self.stacked_widget.setCurrentIndex(2)

            except Exception as e:
                pass

    def actualizar_cronometros_ui(self):
        if self.juego_activo:
            # Cronómetro general de la partida (5 minutos)
            if self.tiempo_total_partida > 0:
                self.tiempo_total_partida -= 1
                minutos = self.tiempo_total_partida // 60
                segundos = self.tiempo_total_partida % 60
                self.lbl_tiempo_partida.setText(f"⏳ Partida: {minutos:02d}:{segundos:02d}")

            # Barra de tiempo del reto actual (Sincronizada con los valores reales del Arduino)
            if self.tiempo_restante_reto > 0:
                self.tiempo_restante_reto -= 1
                self.progress_reto.setValue(self.tiempo_restante_reto)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    ventana = JuegoGestosUI()
    ventana.show()
    sys.exit(app.exec_())
