import os
import time


def clear_console():
    # Очищает экран (работает и в Windows, и в Linux/macOS)
    os.system("cls" if os.name == "nt" else "clear")


def show_menu():
    print("=" * 30)
    print("       ГЛАВНОЕ МЕНЮ")
    print("=" * 30)
    print("1. Вариант первый (Приветствие)")
    print("2. Вариант второй (Калькулятор)")
    print("3. Вариант третий (Текущее время)")
    print("4. Вариант четвертый")
    print("5. Вариант пятый")
    print("6. Вариант шестой")
    print("7. Вариант седьмой")
    print("8. Вариант восьмой")
    print("9. Вариант девятый")
    print("10. Вариант десятый")
    print("-" * 30)
    print("0. Выход из программы")
    print("=" * 30)


def main():
    while True:
        clear_console()
        show_menu()

        choice = input("\nВыберите пункт (0-10): ").strip()

        match choice:
            case "1":
                print("\n-> Выполняется Вариант 1: Привет, мир!")
            case "2":
                print("\n-> Выполняется Вариант 2: 2 + 2 =", 2 + 2)
            case "3":
                print(
                    "\n-> Выполняется Вариант 3: Текущее время:",
                    time.strftime("%H:%M:%S"),
                )
            case "4":
                print("\n-> Заглушка для варианта 4")
            case "5":
                print("\n-> Заглушка для варианта 5")
            case "6":
                print("\n-> Заглушка для варианта 6")
            case "7":
                print("\n-> Заглушка для варианта 7")
            case "8":
                print("\n-> Заглушка для варианта 8")
            case "9":
                print("\n-> Заглушка для варианта 9")
            case "10":
                print("\n-> Заглушка для варианта 10")
            case "0":
                print("\nЗавершение работы...")
                break  # Выход из цикла while True
            case _:
                print("\n[!] Ошибка: введите число от 0 до 10.")

        # Пауза, чтобы пользователь успел прочитать результат перед очисткой экрана
        input("\nНажмите Enter, чтобы вернуться в меню...")


if __name__ == "__main__":
    main()
