#include <Arduino.h>
#include <Servo.h>
Servo mys;
int n = 0, k = 0;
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
const int s1_y = 9; // oy на микрошаг
const int s2_y = 8; // oy на микрошаг
const int magnet = 3; // пин на мосфет магнита
const float x_cf = 40.190, y_cf = 157.713;  // коеффиценты передвижения



//Servo = 9

void wait(int tm = 1000){
  long t = millis();
  while (millis() - t < tm);
}


void go_mm(int x, int y){
  digitalWrite(enablePin, 0); // включение драйверов

  digitalWrite(dirPin, x < 0); // направление мотора по ох
  digitalWrite(dirPin1, y < 0); // направление мотора по oy

  long step_x = abs(x) * x_cf;
  long step_y = abs(y) * y_cf;
  for (int i = 0; i < max(step_x, step_y); i++){
    if (i < step_x) digitalWrite(stepPin, HIGH); // ox
    if (i < step_y) digitalWrite(stepPin1, HIGH); // oy
    delayMicroseconds(300); // Скорость вращения (меньше пауза — быстрее скорость)
    digitalWrite(stepPin, LOW); // ox
    digitalWrite(stepPin1, LOW); // oy    
    delayMicroseconds(300);
  }
  
  digitalWrite(enablePin, 1);
}

void steps(int i = 1, int j = 0){
  digitalWrite(s1_x, i);
  digitalWrite(s1_y, i);
  digitalWrite(s2_x, j);
  digitalWrite(s2_y, j);
}

void down(){
  for (int i = 90; i > 8; i--){
    mys.write(i);
    wait(15);
  }
  wait(800);
}

void up(){
  for (int i = 8; i < 90; i++){
    mys.write(i);
    wait(15);
  }
}

void on_magnet(){ 
  digitalWrite(3, 1);
}
void off_magnet(){ 
  digitalWrite(3, 0);
}

void get(){
  down();
  on_magnet();
  up();
}

void give(){
  down();
  off_magnet();
  up();
}
void setup() {
  Serial.begin(11520);
  // Настраиваем пины на выход
  pinMode(stepPin, OUTPUT);
  pinMode(dirPin, OUTPUT);
  pinMode(stepPin1, OUTPUT);
  pinMode(dirPin1, OUTPUT);
  pinMode(enablePin, OUTPUT);
  pinMode(magnet, OUTPUT);
  pinMode(16, INPUT_PULLUP);
  pinMode(15, INPUT_PULLUP);
  pinMode(s1_x, OUTPUT);
  pinMode(s1_y, OUTPUT);

  pinMode(s2_x, OUTPUT);
  pinMode(s2_y, OUTPUT);
  mys.attach(2);
  off_magnet();
  up();
  steps(); // настраиваем микрошаг
  
  go_mm(100, 95); // слева низ крайняя точка
  get();
  //go_mm(0, 28); // сдвиг на одну клетку вверх
  //go_mm(28, 0); // сдвиг на одну клетку в бок
  go_mm(28 * 8, 28 * 5);
  give();

}

void loop() {
  if (!digitalRead(16)) {
    digitalWrite(enablePin, LOW);
    digitalWrite(dirPin1, 1); 
    digitalWrite(stepPin1, HIGH); // oy
    delayMicroseconds(300); // Скорость вращения (меньше пауза — быстрее скорость)
    digitalWrite(stepPin1, LOW); // oy    
    delayMicroseconds(300);
    digitalWrite(enablePin, 1);
    n++;
  }
  if (!digitalRead(15)) {
    digitalWrite(enablePin, LOW);
    digitalWrite(dirPin, 1); 
    digitalWrite(stepPin, HIGH); // oy
    delayMicroseconds(300); // Скорость вращения (меньше пауза — быстрее скорость)
    digitalWrite(stepPin, LOW); // oy    
    delayMicroseconds(300);
    digitalWrite(enablePin, 1);
    k++;
  }
  Serial.print(n);
  Serial.print(" ");
  Serial.println(k);
  //else off_magnet();
  // for (int i = 10; i < 90; i++){
  //   mys.write(i);
  //   delay(15);
  // }
  // for (int i = 90; i > 10; i--){
  //   mys.write(i);
  //   delay(15);
  // }

}
