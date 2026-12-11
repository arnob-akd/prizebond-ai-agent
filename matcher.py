import reader

PRIZE_TIERS = [
    ("1st", 600000, 1),
    ("2nd", 325000, 1),
    ("3rd", 100000, 2),
    ("4th", 50000, 2),
    ("5th", 10000, 40),
]

MAX_DIFF = 2


def build_prize_map(numbers):
    expected = 0
    for name, amount, count in PRIZE_TIERS:
        expected += count

    if len(numbers) != expected:
        raise ValueError(f"Expected {expected} prize numbers, got {len(numbers)}")

    prize_map = {}
    position = 0

    for name, amount, count in PRIZE_TIERS:
        for _ in range(count):
            prize_map[numbers[position]] = (name, amount)
            position += 1

    return prize_map


def count_different_digits(a, b):
    diff = 0
    for x, y in zip(a, b):
        if x != y:
            diff += 1
    return diff


def find_near_prize(bond, prize_map):
    best_number = None
    best_diff = MAX_DIFF + 1

    for prize_number in prize_map:
        diff = count_different_digits(bond, prize_number)
        if diff < best_diff:
            best_diff = diff
            best_number = prize_number

    return best_number, best_diff


def check_bonds(bonds, prize_map):
    results = []

    for bond in bonds:
        if bond in prize_map:
            name, amount = prize_map[bond]
            results.append({"bond": bond, "status": "WIN", "prize": name, "amount": amount})
            continue

        near, diff = find_near_prize(bond, prize_map)

        if near:
            results.append({"bond": bond, "status": "NEAR", "near": near, "diff": diff})
        else:
            results.append({"bond": bond, "status": "NO"})

    return results


def format_result(r):
    if r["status"] == "WIN":
        return f"{r['bond']}: WIN! {r['prize']} prize, Tk {r['amount']:,}"

    if r["status"] == "NEAR":
        digits = "digit" if r["diff"] == 1 else "digits"
        return (
            f"{r['bond']}: no match, but only {r['diff']} {digits} different "
            f"from {r['near']}. Please check the bond again."
        )

    return f"{r['bond']}: no prize"


def print_results(results):
    for r in results:
        print(format_result(r))


if __name__ == "__main__":
    numbers = reader.get_prize_numbers("data/result.pdf")
    prize_map = build_prize_map(numbers)

    test_bonds = ["0923283", "0021355", "0923288", "0923388", "1111111"]
    print_results(check_bonds(test_bonds, prize_map))