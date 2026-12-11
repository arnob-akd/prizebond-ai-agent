import database
import reader
import matcher

def show_menu():
    print()
    print("=== Prize Bond ===")
    print("1. Add a bond")
    print("2. Show all bonds")
    print("3. Delete a bond")
    print("4. Check bonds against the result")
    print("0. Exit")


def handle_add():
    number = input("Enter bond number: ")

    try:
        added = database.add_bond(number)
    except ValueError as e:
        print("Invalid:", e)
        return

    if added:
        print("Bond added.")
    else:
        print("This bond is already saved.")


def handle_list():
    bonds = database.list_bonds()

    if not bonds:
        print("No bonds saved yet.")
        return

    print(f"Total {len(bonds)} bond(s):")
    for i, bond in enumerate(bonds, start=1):
        print(f"{i}. {bond}")


def handle_delete():
    number = input("Enter the bond number to delete: ")

    if database.delete_bond(number):
        print("Bond deleted.")
    else:
        print("No such bond found.")

def handle_check():
    bonds = database.list_bonds()

    if not bonds:
        print("No bonds saved yet.")
        return

    try:
        numbers = reader.get_prize_numbers("data/result.pdf")
        prize_map = matcher.build_prize_map(numbers)
    except FileNotFoundError:
        print("Result file data/result.pdf was not found.")
        return
    except ValueError as e:
        print("Could not read the result:", e)
        return

    results = matcher.check_bonds(bonds, prize_map)
    matcher.print_results(results)

    print()
    print("Note: please confirm any win with Bangladesh Bank.")
    print("Prize amounts are before the 25% tax deduction.")


def main():
    database.create_table()

    while True:
        show_menu()
        choice = input("Your choice: ").strip()

        if choice == "1":
            handle_add()
        elif choice == "2":
            handle_list()
        elif choice == "3":
            handle_delete()
        elif choice == "4":
            handle_check()
        elif choice == "0":
            print("Goodbye!")
            break
        else:
            print("Please choose 0, 1, 2, 3 or 4.")


if __name__ == "__main__":
    main()