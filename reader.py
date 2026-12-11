import pdfplumber


def read_pdf_text(pdf_path):
    all_text = ""

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                all_text += text + "\n"

    return all_text


def get_prize_numbers(pdf_path):
    text = read_pdf_text(pdf_path)

    numbers = []
    for word in text.split():
        if word.isdigit() and len(word) == 7:
            numbers.append(word)

    if "0000001" in numbers:
        numbers.remove("0000001")

    return numbers


if __name__ == "__main__":
    numbers = get_prize_numbers("data/result.pdf")
    print("Found:", len(numbers), "numbers")
    print("Unique:", len(set(numbers)))
    print(numbers)