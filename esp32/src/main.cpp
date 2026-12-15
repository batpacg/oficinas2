#include "HWCDC.h"
#include <Arduino.h>
#include <HX711.h>
#include <unistd.h>

// = Rasp ======================================================================

enum CATCODE {
  INCERTO = 0,
  RECICLAVEL = 1,
  ORGANICO = 2,
  ELETRONICO = 3,
};

// = Pinout ====================================================================
// PINOS SEGUROS: 4-18, 21, 38-42

// -- Load Cell ----------------------------------------------------------------

// #define PIN_LOAD_CLK 15
// #define PIN_LOAD_DATA 16
// HX711 load_cell;

// -- Step Motor ---------------------------------------------------------------

#define STEP_PRATO_US_DELAY 2000 * 5
#define STEP_SELECAO_US_DELAY 2000 * 4

#define PIN_NEMA_PRATO_DIR 4
#define PIN_NEMA_PRATO_STEP 5
#define PIN_NEMA_PRATO_EN 6

#define PIN_NEMA_SELETOR_DIR 7
#define PIN_NEMA_SELETOR_STEP 15
#define PIN_NEMA_SELETOR_EN 16

// No Nema 17, 200 passos configura revolução completa.
#define STEPANG 1.8
#define ANGLE2STEPS(s) (int)(s / STEPANG)

void seletorStepRot(int steps, bool forward) {
  // digitalWrite(PIN_NEMA_SELETOR_EN, LOW);
  digitalWrite(PIN_NEMA_SELETOR_DIR, forward ? HIGH : LOW);
  digitalWrite(PIN_NEMA_SELETOR_STEP, LOW);
  delayMicroseconds(5);
  for (int i = 0; i < steps; i++) {
    digitalWrite(PIN_NEMA_SELETOR_STEP, HIGH);
    delayMicroseconds(STEP_SELECAO_US_DELAY);
    digitalWrite(PIN_NEMA_SELETOR_STEP, LOW);
    delayMicroseconds(STEP_SELECAO_US_DELAY);
  }
  // digitalWrite(PIN_NEMA_SELETOR_EN, HIGH);
}

void pratoStepRot(int steps, bool forward) {
  // digitalWrite(PIN_NEMA_PRATO_EN, LOW);
  digitalWrite(PIN_NEMA_PRATO_DIR, forward ? HIGH : LOW);
  digitalWrite(PIN_NEMA_PRATO_STEP, LOW);
  delayMicroseconds(5);
  for (int i = 0; i < steps; i++) {
    digitalWrite(PIN_NEMA_PRATO_STEP, HIGH);
    delayMicroseconds(STEP_PRATO_US_DELAY);
    digitalWrite(PIN_NEMA_PRATO_STEP, LOW);
    delayMicroseconds(STEP_PRATO_US_DELAY);
  }
  // digitalWrite(PIN_NEMA_PRATO_EN, HIGH);
}

// =============================================================================

// = Main ======================================================================

void setup() {
  Serial.begin(115200);

  // -- Células de Carga ---------------------------------------------
  // Serial.println("HX711 Demo");
  // Serial.println("Initializing the load_cell");
  // // Initialize library with data output pin, clock input pin and gain
  // factor.
  // // Channel selection is made by passing the appropriate gain:
  // // - With a gain factor of 64 or 128, channel A is selected
  // // - With a gain factor of 32, channel B is selected
  // // By omitting the gain factor parameter, the library
  // // default "128" (Channel A) is used here.
  // load_cell.begin(PIN_LOAD_DATA, PIN_LOAD_CLK);
  // Serial.println("Before setting up the load_cell:");
  // Serial.print("read: \t\t");
  // Serial.println(load_cell.read()); // print a raw reading from the ADC
  // Serial.print("read average: \t\t");
  // Serial.println(load_cell.read_average(
  //     20)); // print the average of 20 readings from the ADC
  // Serial.print("get value: \t\t");
  // Serial.println(
  //     load_cell.get_value(5)); // print the average of 5 readings from the
  //     ADC
  //                              // minus the tare weight (not set yet)
  // Serial.print("get units: \t\t");
  // Serial.println(
  //     load_cell.get_units(5),
  //     1); // print the average of 5 readings from the ADC minus tare weight
  //     (not
  //         // set) divided by the load_cell parameter (not set yet)
  // load_cell.set_scale(
  //     2280.f); // this value is obtained by calibrating the load_cell with
  //     known
  //              // weights; see the README for details
  // load_cell.tare(); // reset the load_cell to 0
  // Serial.println("After setting up the load_cell:");
  // Serial.print("read: \t\t");
  // Serial.println(load_cell.read()); // print a raw reading from the ADC
  // Serial.print("read average: \t\t");
  // Serial.println(load_cell.read_average(
  //     20)); // print the average of 20 readings from the ADC
  // Serial.print("get value: \t\t");
  // Serial.println(
  //     load_cell.get_value(5)); // print the average of 5 readings from the
  //     ADC
  //                              // minus the tare weight, set with tare()
  // Serial.print("get units: \t\t");
  // Serial.println(
  //     load_cell.get_units(5),
  //     1); // print the average of 5 readings from the ADC minus tare weight,
  //         // divided by the load_cell parameter set with set_scale
  // Serial.println("Readings:");

  // -- Motores ------------------------------------------------------
  pinMode(PIN_NEMA_SELETOR_DIR, OUTPUT);
  pinMode(PIN_NEMA_SELETOR_STEP, OUTPUT);
  pinMode(PIN_NEMA_SELETOR_EN, OUTPUT);
  // Liga o motor por padrão.
  digitalWrite(PIN_NEMA_SELETOR_EN, LOW);

  pinMode(PIN_NEMA_PRATO_DIR, OUTPUT);
  pinMode(PIN_NEMA_PRATO_STEP, OUTPUT);
  pinMode(PIN_NEMA_PRATO_EN, OUTPUT);
  // Liga o motor por padrão.
  digitalWrite(PIN_NEMA_PRATO_EN, LOW);
}

void EcoSorter_Rotate(int angle) {
  const bool dir = angle > 0;
  const int a = angle > 0 ? angle : -angle;
  seletorStepRot(ANGLE2STEPS(a), dir);
  pratoStepRot(ANGLE2STEPS(60), true);
  delay(1000);
  pratoStepRot(ANGLE2STEPS(60), false);
  seletorStepRot(ANGLE2STEPS(a), !dir);
}

void loop() {
  // -- Teste da Célula de Carga -------------------------------------
  // https://github.com/bogde/HX711/blob/master/examples/HX711_basic_example/HX711_basic_example.ino
  // Serial.print("one reading:\t");
  // Serial.print(load_cell.get_units(), 1);
  // Serial.print("\t| average(3):\t");
  // Serial.println(load_cell.get_units(3), 1);
  // delay(500);

  // -- Teste dos Motores --------------------------------------------
  // Serial.print("Seletor: ");
  // Serial.println("Girando X graus em um sentido.");
  // seletorStepRot(STEPS60, true);
  // delay(1000);
  // Serial.print("Seletor: ");
  // Serial.println("Retornando para a posição inicial.");
  // seletorStepRot(STEPS60, false);
  // delay(1000);
  //
  // Serial.print("Prato: ");
  // Serial.println("Girando X graus em um sentido.");
  // pratoStepRot(STEPS60, true);
  // delay(1000);
  // Serial.print("Prato: ");
  // Serial.println("Retornando para a posição inicial.");
  // pratoStepRot(STEPS60, false);
  // delay(1000);
  //
  // Serial.println("-----------------------------------------");
  // Serial.println("");

  // -- Teste de Rx/Tx c/Rasp ----------------------------------------
  int message = -1;
  if (Serial.available())
    message = Serial.read();
  switch (message) {
  case RECICLAVEL:
    EcoSorter_Rotate(72);
    delay(3000);
    Serial.println("RECICLAVEL - DONE");
    break;
  case ORGANICO:
    EcoSorter_Rotate(-72);
    delay(3000);
    Serial.println("ORGANICO - DONE");
    break;
  case ELETRONICO:
    EcoSorter_Rotate(180);
    delay(3000);
    Serial.println("ELETRONICO - DONE");
    break;
  default:
    break;
  }
}
