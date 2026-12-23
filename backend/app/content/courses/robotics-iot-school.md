@module Module 1 · Circuits
@lesson Voltage, current and resistance | 20
# Voltage, current and resistance

Every robot runs on electricity. You need only three words to understand a circuit, and water in a pipe helps you to picture them.

| Word | Water | Unit | Letter |
|---|---|---|---|
| **Voltage** | The pressure that pushes the water | volt (V) | V |
| **Current** | How much water flows each second | ampere (A) | I |
| **Resistance** | How narrow the pipe is | ohm (Ω) | R |

More pressure means more flow. A narrower pipe means less flow.

## Ohm's law

> V = I × R, so I = V ÷ R and R = V ÷ I

**Example.** A 5 V supply is connected to a 250 Ω resistor. The current is 5 ÷ 250 = 0.02 A. Small currents are written in **milliampere**: 1 A = 1,000 mA, so this is **20 mA**.

```python
voltage = 5
resistance = 250
print(voltage / resistance * 1000)    # 20.0
```

## A circuit is a circle

Current flows only if there is a closed way from the plus side (+) of the battery, through the parts, and back to the minus side (−). The minus side is often called **ground** (GND). If the circle is open anywhere, nothing works. A switch does just that: it opens and closes the circle.

## Short circuits

If you connect + and − directly with a wire, there is almost no resistance, and the current becomes huge. The wire gets hot, and a battery can catch fire. **Never do this**, not even for a moment.

## Conductors and insulators

Copper, iron and salty water let the current through: they are **conductors**. Plastic, dry wood and rubber don't: they are **insulators**. That is why cables are copper inside and plastic outside.

## Safety

- Use only batteries and USB (5 V) for your experiments.
- **Never** work with the 220 V from the wall socket. It can kill you.
- Switch the power off before you change a circuit.
- Something smells or becomes hot? Take the power away first, and think afterwards.
- Don't open, bend or pierce lithium batteries from phones.

## Practice

1. A 9 V battery is connected to a 450 Ω resistor. How large is the current in mA?
2. You want 10 mA from 5 V. Which resistance do you need?
3. Your lamp doesn't light up. Name three places where the circle could be open.

*Answers: 1. 9 ÷ 450 = 0.02 A = 20 mA. 2. 5 ÷ 0.01 = 500 Ω. 3. For example a loose wire, an open switch, a broken lamp or an empty battery.*

@lesson LEDs, buttons and breadboards | 20
# LEDs, buttons and breadboards

Three parts are enough for your first real circuit, and you don't need to solder.

## The LED

An **LED** is a small lamp that needs very little power. It has two rules.

**1. It has a direction.** The long leg is plus (**anode**), the short leg is minus (**cathode**). The wrong way round, it stays dark.

**2. It needs a resistor.** An LED can't limit the current by itself. Without a resistor, too much flows and it burns out.

How large should the resistor be? A red LED uses about 2 V. If the supply gives 5 V, 3 V are left for the resistor. With a common 220 Ω resistor:

```python
current = (5 - 2) / 220 * 1000
print(round(current, 1))    # 13.6
```

13.6 mA is bright, and below the 20 mA that most small LEDs can take. A larger resistor makes the LED darker, but it is always safe.

## The breadboard

A **breadboard** is a plastic board with many holes. Under the holes, metal strips connect some of them:

```text
  +  o o o o o o o o     long line: plus
  -  o o o o o o o o     long line: minus

  a  o o o o o
  b  o o o o o
  c  o o o o o           each column a to e
  d  o o o o o           is connected
  e  o o o o o
  ----- gap -----
  f  o o o o o
  g  o o o o o           each column f to j
  h  o o o o o           is connected
  i  o o o o o
  j  o o o o o
```

- Two legs in the **same column** (on the same side of the gap) are connected.
- So an LED must stand with its legs in **two different columns**. In the same column, the current passes by it.
- On some boards the long lines are interrupted in the middle.

## The first circuit

1. + of the supply to the plus line, − to the minus line.
2. A wire from the plus line to column 5.
3. The resistor from column 5 to column 10.
4. The LED: long leg in column 10, short leg in column 11.
5. A wire from column 11 to the minus line.

Follow it with your finger: plus, resistor, LED, minus. The circle is closed.

It doesn't matter whether the resistor stands before or after the LED. The same current flows everywhere in the circle.

## The button

A **push button** closes the circle as long as you press it. Put it between the plus line and the resistor, and the LED lights only while you press.

Small buttons have four legs, and two of them are always connected with each other. If your LED is always on, turn the button by a quarter turn.

## Colours of wires

Use red for plus and black for minus. The electricity doesn't care, but you will find mistakes faster.

## Practice

1. Your LED stays dark. What do you check first, second and third?
2. How large is the current with a 1,000 Ω resistor (5 V supply, 2 V LED)?
3. Why is it a mistake to put both legs of the LED in the same column?

*Answers: 1. For example the direction of the LED, the columns, then the supply. 2. 3 ÷ 1000 = 3 mA: safe, but not so bright. 3. The strip connects both legs, so no current flows through the LED.*

@lesson Simulate a circuit | 20
# Simulate a circuit

You can learn robotics without buying anything. A **simulator** in the browser behaves like a real circuit. Nothing burns, and nothing costs money.

## Two free simulators

| | Good for |
|---|---|
| **Tinkercad Circuits** (tinkercad.com) | Beginners: batteries, LEDs and breadboards, as they really look. You need an account. |
| **Wokwi** (wokwi.com) | Programs for the Arduino and the ESP32, with many sensors. You can try it without an account. |

If you are under 13, ask a parent or teacher before you make an account. Both work best on a computer or a tablet.

## Your first simulation in Tinkercad

1. Sign in, choose **Circuits**, and create a new circuit.
2. Drag these to the work area: a small breadboard, an LED, a resistor and a 9 V battery.
3. Click the resistor and set it to 470 Ω. For 9 V you need more than for 5 V: (9 − 2) ÷ 470 is about 15 mA.
4. Put the parts together as in the last lesson. Click on a hole to start a wire, and click again to end it.
5. Click **Start Simulation**.

The LED lights up. Now play.

## Three experiments

**1. Turn the LED round.** It goes dark, but nothing breaks.

**2. Take a smaller resistor.** At 50 Ω the simulator shows a warning at the LED. 7 ÷ 50 is 140 mA, far too much. In reality you would have a dead LED now.

**3. Measure.** Add a **multimeter**. To measure voltage, put it *next to* the part, with one leg on each side. To measure current, open the circle and put it *into* the way.

## Two LEDs: in series or in parallel?

- **In series**, they stand one behind the other in the same circle. If one breaks, both go out. The voltage is shared, so two red LEDs need 4 V together.
- **In parallel**, each has its own way and its own resistor. If one breaks, the other goes on. The lamps in your house are connected like this.

Build both and take one LED out while the simulation runs.

## Where a simulator lies

A simulator is a **model**, and models leave things out. Its wires are never loose, its batteries never empty, and its sensors never dirty. When you build the real thing later, first ask: "What did the simulator leave out?"

## Practice

1. Build a circuit in which a button switches an LED on.
2. Build two LEDs in parallel, each with its own resistor. How large is the current from the battery compared with one LED?
3. Three red LEDs in series on a 5 V supply stay dark. Why?

*Answers: 2. About twice as large. 3. They need about 6 V together, and there are only 5 V.*

@module Module 2 · Microcontrollers
@lesson What is a microcontroller? | 15
# What is a microcontroller?

A washing machine, a microwave, a toy car, a rice cooker with a display: in each there is a tiny computer that does only one job. This is a **microcontroller**.

## A small computer on one chip

| | Laptop | Arduino Uno | ESP32 |
|---|---|---|---|
| Job | Everything | One program | One program, with internet |
| Working memory | about 8 GB | 2 KB | about 520 KB |
| Speed | several GHz | 16 MHz | up to 240 MHz |
| Wi-Fi | Yes | No | Yes |
| Starts in | many seconds | about a second | about a second |

2 KB sounds ridiculous, but it is enough to steer a robot. And it needs so little power that a battery can feed it for a long time.

An **Arduino** is a board that carries a microcontroller together with a USB plug, a power supply and numbered pins, so that you can start at once.

## Pins: the hands and ears

The chip talks to the world through its **pins**.

- **Digital output**: switch something on or off. On means 5 V, off means 0 V.
- **Digital input**: ask "Is there voltage?", for example at a button.
- **Analog input** (A0 to A5 on the Uno): measure *how much*. The Uno turns 0 to 5 V into a number from 0 to 1023.
- **PWM** (pins with a ~): switch on and off so quickly that an LED seems half bright.
- **5V** and **GND**: plus and minus for your parts.

A pin of the Uno can give about 20 mA. That is enough for an LED. It isn't enough for a motor: you need a driver for that, as you will see in Module 3.

## Sense, think, act

Every robot does the same thing again and again:

```text
Sense  ->  Think  ->  Act
  ^                    |
  +--------------------+
```

- **Sense**: a sensor measures light, distance or temperature.
- **Think**: the program decides.
- **Act**: a motor, a lamp or a loudspeaker does something.

A street lamp that switches on by itself: it senses darkness, compares it with a limit, and switches the lamp. Is it a robot? A very simple one.

## Practice

1. Name three things at home that probably contain a microcontroller.
2. Describe sense, think and act for an automatic door.
3. The Uno shows the number 512 at an analog pin. About how many volts are there?

*Answers: 2. It senses a person with a motion sensor, decides "Someone is near", and opens the door with a motor. 3. 512 of 1023 is about half, so 2.5 V.*

@lesson Blink: your first program | 25
# Blink: your first program

The first program for every microcontroller makes an LED blink. If it blinks, everything works: the board, the program and you.

## Open the simulator

Go to wokwi.com, choose **Arduino Uno** and start a new project. On the left is the program, on the right the board. (On a real board you use the Arduino IDE and a USB cable. The program is the same.)

## The program

```cpp
const int LED = 13;

void setup() {
  pinMode(LED, OUTPUT);
}

void loop() {
  digitalWrite(LED, HIGH);
  delay(1000);
  digitalWrite(LED, LOW);
  delay(1000);
}
```

Press the green start button. The small LED on the board blinks, because it is connected to pin 13.

## Line by line

| Line | Meaning |
|---|---|
| `const int LED = 13;` | Give pin 13 a name. A name is easier to read than a number |
| `void setup() { … }` | Runs **once**, at the start |
| `pinMode(LED, OUTPUT);` | This pin gives something out |
| `void loop() { … }` | Runs **again and again**, until the power is off |
| `digitalWrite(LED, HIGH);` | 5 V on the pin: on |
| `delay(1000);` | Wait 1,000 milliseconds, which is 1 second |

This language is **C++**. Each command ends with a **semicolon**, and curly brackets show what belongs together. Most beginners' errors are a missing `;`.

## Your own LED

Add an LED and a 220 Ω resistor: pin 8 → resistor → long leg, and short leg → GND. Then change the first line to `const int LED = 8;`. Because you gave the pin a name, one change is enough.

## A traffic light

```cpp
const int RED = 10;
const int YELLOW = 9;
const int GREEN = 8;

void setup() {
  pinMode(RED, OUTPUT);
  pinMode(YELLOW, OUTPUT);
  pinMode(GREEN, OUTPUT);
}

void show(int pin, int ms) {
  digitalWrite(pin, HIGH);
  delay(ms);
  digitalWrite(pin, LOW);
}

void loop() {
  show(RED, 5000);
  show(GREEN, 4000);
  show(YELLOW, 1500);
}
```

`show` is a **function** that we wrote ourselves: switch a lamp on, wait, switch it off. Without it, you would write the same three lines three times.

## With a button

```cpp
const int BUTTON = 2;
const int LED = 8;

void setup() {
  pinMode(BUTTON, INPUT_PULLUP);
  pinMode(LED, OUTPUT);
}

void loop() {
  if (digitalRead(BUTTON) == LOW) {
    digitalWrite(LED, HIGH);
  } else {
    digitalWrite(LED, LOW);
  }
}
```

Connect the button between pin 2 and GND. `INPUT_PULLUP` holds the pin at 5 V as long as nobody presses. When you press, the pin is connected to ground. So **pressed means LOW**, which surprises everyone at first.

## Practice

1. Make the LED blink like a heartbeat: two short flashes and then a pause.
2. Blink SOS in Morse code: three short, three long, three short.
3. While `delay(5000)` runs, the board doesn't notice a button. Why?

*Answer to 3: `delay` means "do nothing". The program goes on to `digitalRead` only when the time is over.*

@lesson Reading a sensor | 25
# Reading a sensor

With sensors, your circuit notices what happens around it. You learn to read a number, print it and decide with it.

## A knob as a sensor

A **potentiometer** is a resistor that you can turn, like the volume knob of a radio. In Wokwi, add a potentiometer and connect it: one outer leg to 5V, the other to GND, and the middle one (SIG) to A0.

```cpp
void setup() {
  Serial.begin(9600);
}

void loop() {
  int value = analogRead(A0);
  Serial.println(value);
  delay(200);
}
```

`Serial.println` sends the number to your computer. Turn the knob and watch the numbers go from **0** to **1023**.

Why 1023? The Uno measures with 10 bits, and 10 bits have 1,024 possibilities: from 0 to 1023.

## From the number to volts

```python
value = 409
print(round(value / 1023 * 5, 2))    # 2.0
```

In the Arduino program, write `value * 5.0 / 1023`. If you write `5` and not `5.0`, C++ calculates with whole numbers and cuts off the rest. That is a famous trap.

## Decide

```cpp
const int LED = 8;
const int LIMIT = 300;

void setup() {
  pinMode(LED, OUTPUT);
}

void loop() {
  if (analogRead(A0) < LIMIT) {
    digitalWrite(LED, HIGH);
  } else {
    digitalWrite(LED, LOW);
  }
  delay(100);
}
```

Replace the knob by a light sensor, and you have a lamp that switches itself on in the dark.

How do you find the limit? **Measure!** Print the values in the light and in the dark, and choose a number between them. This is called **calibrating**.

## Flicker

If the value is close to the limit, it jumps: 299, 301, 298, 302. The lamp flickers. The trick is to use **two** limits: on below 280, off above 320. In between, nothing changes. A refrigerator does the same.

## Useful sensors

| Sensor | Measures | Example |
|---|---|---|
| Light sensor (LDR) | Brightness | Street lamp |
| DHT22 | Temperature and humidity | Weather station |
| HC-SR04 | Distance with ultrasound | Parking help |
| PIR | Movement of people | Alarm |
| Soil moisture | Water in the soil | Watering plants |

## Distance by echo

The HC-SR04 works like a bat. It sends a sound that you can't hear and measures the time until the echo comes back. Sound travels about 0.0343 cm in one microsecond. The sound goes there **and back**, so divide by 2:

```python
time_us = 2000
print(round(time_us * 0.0343 / 2, 1))    # 34.3
```

An echo after 2,000 microseconds means that the wall is about 34 cm away.

## Sensors aren't perfect

Measure the same thing ten times, and you get ten slightly different numbers. Take the average of several measurements, and throw away values that are impossible, such as 200 °C in a classroom.

## Practice

1. Let the brightness of an LED on pin 9 follow the knob. Hint: `analogWrite(9, value / 4);`. Why divide by 4?
2. An echo comes back after 2,915 microseconds. How far away is the wall?
3. Your light sensor shows 120 in the dark and 780 in the light. Choose a limit.

*Answers: 1. analogRead gives 0 to 1023, and analogWrite needs 0 to 255. 2. 2915 × 0.0343 ÷ 2 ≈ 50 cm. 3. About 450, in the middle. Any value well between the two works.*

@module Module 3 · Robots and the Internet of Things
@lesson Motors and movement | 20
# Motors and movement

Now your robot starts to move. There are three kinds of motors that you meet all the time.

| Motor | What it does | Used for |
|---|---|---|
| **DC motor** | Turns as long as there is power | Wheels, fans |
| **Servo** | Turns to an angle and stays there | Arms, steering |
| **Stepper motor** | Turns in small, exact steps | 3D printers |

## A servo

A servo has three wires: plus, minus (GND) and signal. In Wokwi, add a servo and connect it to 5V, GND and pin 9.

```cpp
#include <Servo.h>

Servo arm;

void setup() {
  arm.attach(9);
}

void loop() {
  arm.write(0);
  delay(1000);
  arm.write(90);
  delay(1000);
}
```

`arm.write(90)` means: go to 90 degrees. Most small servos can turn from 0 to 180.

## A DC motor needs help

A motor needs far more current than a pin can give, often several hundred mA. If you connect it directly to a pin, you can destroy the board.

So you use a **motor driver** (for example the L298N) with its own battery. The pin only gives the order, and the driver switches the large current. It is like a light switch: your finger doesn't produce the light.

Always connect the **GND** of the battery with the GND of the Arduino. Otherwise the signal has no common zero.

## How a robot with two wheels steers

It doesn't need a steering wheel. The two motors are enough:

| Left wheel | Right wheel | The robot |
|---|---|---|
| forward | forward | goes straight ahead |
| forward | stop | turns right |
| stop | forward | turns left |
| forward | backward | turns on the spot, to the right |
| backward | backward | goes back |

## How far does it go?

With each turn of the wheel, the robot moves forward by the circumference of the wheel, π × diameter:

```python
import math
diameter = 6.5
one_turn = math.pi * diameter
print(round(one_turn, 1))          # 20.4
print(round(100 / one_turn, 1))    # 4.9
```

With 6.5 cm wheels, you need almost 5 turns for one metre. In reality the wheels slip, and two motors are never exactly equal. After some metres, the robot drives a curve. That is why good robots **measure** where they are and correct themselves. This is called **feedback**.

## Avoiding a wall

As steps:

1. Measure the distance.
2. Is it less than 20 cm? Stop, go back a little and turn right.
3. Otherwise drive forward.
4. Start again.

Sense, think, act. A robot vacuum cleaner began with not much more than this.

## Practice

1. Let the servo move slowly from 0 to 180 degrees. Hint: `for (int a = 0; a <= 180; a++) { arm.write(a); delay(15); }`
2. The left wheel goes backward and the right wheel forward. What does the robot do?
3. A wheel has a diameter of 10 cm. How far does the robot go in 3 turns?

*Answers: 2. It turns on the spot, to the left. 3. 3 × 3.14 × 10 ≈ 94 cm.*

@lesson Smart devices and the cloud | 20
# Smart devices and the cloud

If a device has sensors **and** a connection to the internet, it belongs to the **Internet of Things**, IoT for short. A watch that counts your steps, a camera at the door and a sensor that warns of a flood are examples.

## The way of a measurement

```text
Sensor -> Microcontroller -> Wi-Fi -> Server (cloud) -> App on your phone
```

1. The sensor measures 31.5 °C.
2. The microcontroller (often an ESP32, because it has Wi-Fi) sends the number.
3. A server stores it, together with the time.
4. The app shows it as a chart, or sends a warning.

Commands can go the other way: you press "Fan on", and the server tells the device.

## How devices talk

Many use **MQTT**. It works like a notice board with topics:

- The sensor writes to the topic `home/kitchen/temperature`.
- Everyone who has **subscribed** to this topic gets the message.

The sensor doesn't need to know who reads it. So you can add a second app later without changing the sensor.

The message is often written in **JSON**, a simple form that people and programs can read:

```python
import json
message = '{"sensor": "kitchen", "temperature": 31.5}'
data = json.loads(message)
print(data["temperature"] > 30)    # True
```

## Useful in Bangladesh

- **Rivers**: sensors measure the water level, and villages are warned earlier.
- **Farming**: water the field only when the soil is dry. That saves water and diesel.
- **Air**: sensors for fine dust show when it is better not to do sports outside.
- **Shops**: a refrigerator for vaccines raises the alarm if it gets too warm.

## What if the internet is gone?

Good devices also work **offline**. The watering must not stop because the Wi-Fi is down. So let the device decide the important things itself, and use the cloud for charts and messages.

## Safety and privacy

Every device on the internet can be attacked.

- Change the **standard password** at once. Thousands of cameras were taken over because it was still "admin".
- Install updates.
- Does this device need a camera or a microphone at all? Who can see the pictures?
- A sensor that shows when nobody is at home is also interesting for thieves.
- Tell people if a camera records them.

## Is "smart" always better?

A lamp that needs an app, an account and Wi-Fi isn't better than a switch. Ask first: which problem does it solve?

## Practice

1. Draw the way of a measurement for a smart doorbell.
2. An IoT device measures once every minute. How many measurements are that in one day?
3. Write two questions to ask before you buy a camera for the house.

*Answers: 2. 60 × 24 = 1,440. 3. For example: Where are the videos stored, and who can see them? Does it get updates, and can I change the password?*

@lesson Project: a plant-watering alarm | 25
# Project: a plant-watering alarm

You build a device that reports when a plant is thirsty. It uses everything from this course: a circuit, a sensor, a limit and a decision.

## 1. Plan

| | |
|---|---|
| **Sense** | Moisture of the soil at A0 |
| **Think** | Is it drier than the limit? |
| **Act** | Red LED and a short beep. Otherwise a green LED |

## 2. Build it in Wokwi

Wokwi's standard parts don't include a soil sensor, so a **potentiometer** plays its part. Turning the knob is the drying soil.

| Part | Connect to |
|---|---|
| Potentiometer: outer legs, middle leg | 5V and GND, A0 |
| Red LED with a 220 Ω resistor | Pin 8 and GND |
| Green LED with a 220 Ω resistor | Pin 9 and GND |
| Buzzer | Pin 10 and GND |

## 3. The program

```cpp
const int SENSOR = A0;
const int RED = 8;
const int GREEN = 9;
const int BUZZER = 10;

const int DRY = 600;   // above this: thirsty
const int WET = 500;   // below this: fine again

bool thirsty = false;

int measure() {
  long sum = 0;
  for (int i = 0; i < 10; i++) {
    sum += analogRead(SENSOR);
    delay(10);
  }
  return sum / 10;
}

void setup() {
  Serial.begin(9600);
  pinMode(RED, OUTPUT);
  pinMode(GREEN, OUTPUT);
  pinMode(BUZZER, OUTPUT);
}

void loop() {
  int value = measure();
  Serial.println(value);

  if (value > DRY) thirsty = true;
  if (value < WET) thirsty = false;

  digitalWrite(RED, thirsty ? HIGH : LOW);
  digitalWrite(GREEN, thirsty ? LOW : HIGH);

  if (thirsty) {
    tone(BUZZER, 880, 200);
  }
  delay(2000);
}
```

- `measure()` takes the average of 10 measurements, so that one wrong value does no harm.
- Two limits stop the flickering. Between 500 and 600, everything stays as it was.
- `thirsty ? HIGH : LOW` is a short if: HIGH if thirsty, otherwise LOW.
- `tone(BUZZER, 880, 200)` plays a tone of 880 hertz for 200 milliseconds.

## 4. Test

Write down what you expect before you turn the knob:

| Knob | Expected | Seen |
|---|---|---|
| 300 | Green, quiet | |
| 550, coming from 300 | Still green | |
| 700 | Red, beep | |
| 550, coming from 700 | Still red | |
| 400 | Green again | |

## 5. With a real plant

With many **capacitive** soil sensors, dry soil gives a **higher** number, as in this program. Others do it the other way round. So calibrate:

1. Hold the sensor in dry air and write the number down.
2. Put it into a glass of water, only up to the line, and write the number down.
3. Choose DRY and WET between the two. Leave a gap between them.
4. If your sensor gives lower numbers for dry soil, turn the two comparisons round.

Keep the electronics dry, and use USB or batteries only.

## 6. Make it better

- Beep only during the day. (A light sensor knows when that is.)
- Beep once an hour and not every 2 seconds. Your family will thank you.
- With an ESP32, send the value to your phone.
- With a small pump and a driver, let it water the plant by itself. Limit the time the pump may run. What happens otherwise if the sensor falls out of the pot?

## Show your work

Save the link of your Wokwi project, a picture of it and three sentences: the problem, your solution, and what you would improve. Add it to your projects on IccheGhuri.

## Practice

1. Why does the program need the variable `thirsty`? Couldn't you compare with one limit?
2. Do the tests in the table. Is everything as expected?
3. The sensor's cable breaks, and the value jumps around. How could the program notice that?

*Answers: 1. Between the two limits, it must remember the last state. With one limit it would flicker. 3. For example: if the 10 measurements differ a lot from each other, or if the value is outside the range that you calibrated, show an error.*

## What's next

You can build circuits, program a microcontroller and plan a device. Go on with **Coding with Scratch & Python** to become better at programming, or with **AI & Machine Learning Basics** to see how a robot could learn to recognise things.
