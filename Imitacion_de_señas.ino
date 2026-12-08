#include <Wire.h>
#include <DFRobot_HuskylensV2.h>

HuskylensV2 huskylens;

// Configuracion del juego
const unsigned long DURACION_JUEGO = 300000;  // 5 minutos
const unsigned long TIEMPO_INICIAL = 10000;   // 10 segundos
const unsigned long REDUCCION_TIEMPO = 2000;  // Reduce 2 segundos por acierto
const unsigned long TIEMPO_MINIMO = 3000;     // Minimo 3 segundos por reto
const unsigned long TIEMPO_TRANSICION = 3000; // 3 segundos de respiro entre gestos

int objetivo = 0;
int objetivoAnterior = 0;
int puntos = 0;
int aciertos = 0;

unsigned long inicioJuego = 0;
unsigned long inicioRonda = 0;
unsigned long inicioTransicion = 0;
unsigned long tiempoRonda = TIEMPO_INICIAL;
unsigned long tiempoSiguienteRonda = TIEMPO_INICIAL;

bool juegoActivo = false;
bool juegoTerminado = false;
bool enPausaTransicion = false; // Estado para esperar los 3 segundos sin congelar

// Nombre de cada gesto
const char* nombreGesto(int id) {
  switch (id) {
    case 1: return "MANO ABIERTA";
    case 2: return "PUNO CERRADO";
    case 3: return "SIGNO DE PAZ";
    case 4: return "PISTOLA";
    case 5: return "MEDIO CORAZON";
    default: return "DESCONOCIDO";
  }
}

// Preparar un reto nuevo
void nuevoReto() {
  objetivoAnterior = objetivo;

  do {
    objetivo = random(1, 6);
  } while (objetivo == objetivoAnterior);

  tiempoRonda = tiempoSiguienteRonda;
  inicioRonda = millis();
  enPausaTransicion = false; // Salimos de la pausa y arrancamos la ronda

  Serial.println();
  Serial.println("----------------------");
  Serial.print("RETO: ");
  Serial.println(nombreGesto(objetivo));

  Serial.print("Tiempo disponible: ");
  Serial.print(tiempoRonda / 1000);
  Serial.println(" segundos");

  Serial.print("Puntuacion: ");
  Serial.println(puntos);
  Serial.println("----------------------");

  // Reducir el tiempo del siguiente reto asegurando el mínimo de 3 segundos
  if (tiempoSiguienteRonda > TIEMPO_MINIMO) {
    tiempoSiguienteRonda -= REDUCCION_TIEMPO;

    if (tiempoSiguienteRonda < TIEMPO_MINIMO) {
      tiempoSiguienteRonda = TIEMPO_MINIMO;
    }
  }
}

// Mostrar resultados finales
void finalizarJuego(const char* motivo) {
  juegoActivo = false;
  juegoTerminado = true;
  enPausaTransicion = false;

  Serial.println();
  Serial.println("======================");
  Serial.println("     FIN DEL JUEGO");
  Serial.println("======================");

  Serial.print("Motivo: ");
  Serial.println(motivo);

  Serial.print("Puntuacion final: ");
  Serial.println(puntos);

  Serial.print("Aciertos: ");
  Serial.println(aciertos);

  Serial.println();
  Serial.println("Escribe R y pulsa Enter para volver a jugar.");
}

// Iniciar o reiniciar la partida
void iniciarJuego() {
  // Limpiar completamente el buffer serial al reiniciar
  while(Serial.available() > 0) {
    Serial.read();
  }

  objetivo = 0;
  objetivoAnterior = 0;
  puntos = 0;
  aciertos = 0;

  tiempoRonda = TIEMPO_INICIAL;
  tiempoSiguienteRonda = TIEMPO_INICIAL;

  juegoTerminado = false;
  juegoActivo = true;
  enPausaTransicion = false;

  inicioJuego = millis();

  Serial.println();
  Serial.println("======================");
  Serial.println("   NUEVA PARTIDA");
  Serial.println("======================");
 
  nuevoReto();
}

void revisarSenales() {
  while (Serial.available() > 0) {
    char senal = Serial.read();

    if (senal == 'i' || senal == 'I' || senal == 'r' || senal == 'R') {
      iniciarJuego();
    }
  }
}

void setup() {
  Serial.begin(115200);
  Wire.begin();

  while (!huskylens.begin(Wire)) {
    delay(1000);
  }

  huskylens.switchAlgorithm(ALGORITHM_HAND_RECOGNITION);
  delay(500);

  randomSeed(analogRead(A0));
}

void loop() {
  revisarSenales();

  if (!juegoActivo) {
    return;
  }

  // Limite total de la partida: 5 minutos
  if (millis() - inicioJuego >= DURACION_JUEGO) {
    finalizarJuego("Se acabaron los 5 minutos");
    return;
  }

  // Si estamos en pausa de transición (los 3 segundos de respiro)
  if (enPausaTransicion) {
    if (millis() - inicioTransicion >= TIEMPO_TRANSICION) {
      // Pasaron los 3 segundos, limpiamos la cámara y lanzamos nuevo reto
      huskylens.getResult(ALGORITHM_HAND_RECOGNITION);
      nuevoReto();
    }
    return; // No evaluamos juego mientras descansa
  }

  // Leer los resultados de la camara
  huskylens.getResult(ALGORITHM_HAND_RECOGNITION);

  if (huskylens.available(ALGORITHM_HAND_RECOGNITION)) {
    Result *gesto = huskylens.getCachedCenterResult(ALGORITHM_HAND_RECOGNITION);

    if (gesto != NULL) {
      int ID = RET_ITEM_NUM(gesto, Result, ID);

      if (ID >= 1 && ID <= 5) {
        if (ID == objetivo) {
          // Respuesta correcta
          puntos += 10;
          aciertos++;

          Serial.println();
          Serial.println("CORRECTO!");
          Serial.print("Gesto: ");
          Serial.println(nombreGesto(ID));
          Serial.print("Puntos: ");
          Serial.println(puntos);

          // Activamos la pausa de transición por 3 segundos sin bloquear el sistema
          enPausaTransicion = true;
          inicioTransicion = millis();
          return;

        } else {
          // Gesto incorrecto (Un solo error termina)
          Serial.println();
          Serial.println("GESTO INCORRECTO!");
          Serial.print("Se esperaba: ");
          Serial.println(nombreGesto(objetivo));
          Serial.print("Hiciste: ");
          Serial.println(nombreGesto(ID));

          finalizarJuego("Realizaste un gesto incorrecto");
          return;
        }
      }
    }
  }

  // Si se agota el tiempo del reto
  if (millis() - inicioRonda >= tiempoRonda) {
    finalizarJuego("Se agoto el tiempo del reto");
    return;
  }

  delay(50);
}



