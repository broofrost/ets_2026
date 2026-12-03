#include <Arduino.h>
#include <Servo.h>
Servo mys;
// // Явно указываем пин встроенного синего светодиода для 30-пиновой ESP32
// const int ledPin = 25; 

// void setup() {
//   // Настраиваем пин на выход
//   pinMode(ledPin, OUTPUT);
// }

// void loop() {
//   digitalWrite(ledPin, HIGH);   // Включаем светодиод
//   delay(1000);                  // Ждем 1 секунду
//   digitalWrite(ledPin, LOW);    // Выключаем светодиод
//   delay(1000);                  // Ждем 1 секунду
// }

// Назначение пинов Arduino
const int stepPin   = 7;  // Пин генерации шагов
const int dirPin    = 6;  // Пин направления вращения
const int stepPin1   = 12;  // Пин генерации шагов
const int dirPin1    = 11;  // Пин направления вращения
const int enablePin = 10;  // Пин включения/выключения драйвера (EN)
const int s1_x = 14; // ox на микрошаг
const int s2_x = 13; // ox на микрошаг
const int s1_y = 8; // oy на микрошаг
const int s2_y = 9; // oy на микрошаг
const int magnet = 3; // пин на мосфет магнита
const float nema_cf = 17.15;
//Servo = 9
void go_ox(int mm){
  digitalWrite(dirPin, mm > 0); 
  // Делаем 200 шагов (один полный оборот в стандартном режиме)
  // Для микрошага 1/16 (по умолчанию у TMC2208) увеличьте до 3200
  for(int x = 0; x < mm * nema_cf; x++) {
    digitalWrite(stepPin, HIGH); // ox
    delayMicroseconds(1000); // Скорость вращения (меньше пауза — быстрее скорость)
    digitalWrite(stepPin, LOW); // ox
    delayMicroseconds(1000);
  }
}
void go_oy(int mm){
  digitalWrite(dirPin1, mm > 0); 
  // Делаем 200 шагов (один полный оборот в стандартном режиме)
  // Для микрошага 1/16 (по умолчанию у TMC2208) увеличьте до 3200
  for(int x = 0; x < mm * nema_cf; x++) {
    digitalWrite(stepPin1, HIGH); // oy
    delayMicroseconds(1000); // Скорость вращения (меньше пауза — быстрее скорость)
    digitalWrite(stepPin1, LOW); // oy    
    delayMicroseconds(1000);
  }
}

void steps(int i = 0, int j = 0){
  digitalWrite(s1_x, i);
  digitalWrite(s1_y, i);
  digitalWrite(s2_x, j);
  digitalWrite(s2_y, j);
}

void down(){
  for (int i = 90; i > 0; i--){
    mys.write(i);
    delay(15);
  }
}

void up(){
  for (int i = 0; i < 90; i++){
    mys.write(i);
    delay(15);
  }
}

void on_magnet(){ 
  digitalWrite(3, 1);
}
void off_magnet(){ 
  digitalWrite(3, 0);
}
void setup() {
  // Настраиваем пины на выход
  pinMode(stepPin, OUTPUT);
  pinMode(dirPin, OUTPUT);
  pinMode(stepPin1, OUTPUT);
  pinMode(dirPin1, OUTPUT);
  pinMode(enablePin, OUTPUT);
  pinMode(magnet, OUTPUT);

  pinMode(s1_x, OUTPUT);
  pinMode(s1_y, OUTPUT);
  pinMode(s2_x, OUTPUT);
  pinMode(s2_y, OUTPUT);
  mys.attach(2);
  off_magnet();

  up();
  steps(); // настраиваем микрошаг
  digitalWrite(enablePin, LOW); // Включаем драйвер (у TMC2208 LOW = драйвер ВКЛЮЧЕН)
  
  go_ox(100);
  go_oy(100);
  // down();
  // on_magnet();
  // up();
  // go_ox(100);
  // down();
  // off_magnet();
  // up();

}

void loop() {
  // for (int i = 10; i < 90; i++){
  //   mys.write(i);
  //   delay(15);
  // }
  // for (int i = 90; i > 10; i--){
  //   mys.write(i);
  //   delay(15);
  // }

}
