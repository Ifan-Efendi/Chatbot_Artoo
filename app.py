from flask import Flask, render_template, request, jsonify
import json
import os
import re
import difflib

app = Flask(__name__)

DATA_PATH = os.path.join(os.path.dirname(__file__), "data.json")

def load_data():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

data = load_data()
qa_pairs = data["qa_pairs"]
items = data["items"]
product_dict = {i["name"]: i["price"] for i in items}

cart_memory = {}

def clean(text):
    return text.lower().replace("?", "").strip()

def detect_purchase(msg):
    msg = clean(msg)
    nums = re.findall(r"\d+", msg)
    if not nums:
        return None

    cart = {}
    for product in product_dict:
        for num in nums:
            if f"{product} {num}" in msg:
                cart[product] = int(num)

    return cart if cart else None

def fuzzy_match(user_question):
    cleaned = clean(user_question)
    questions = [clean(q["question"]) for q in qa_pairs]
    match = difflib.get_close_matches(cleaned, questions, n=1, cutoff=0.6)
    if match:
        matched_q = match[0]
        for q in qa_pairs:
            if clean(q["question"]) == matched_q:
                return q["answer"]
    return None


def get_smart_answer(message):
    global cart_memory
    msg = clean(message)

    if "harga" in msg:
        for product in product_dict:
            if product in msg:
                return f"Harga {product} adalah Rp {product_dict[product]:,} kak."

    new_order = detect_purchase(msg)
    if new_order:
        for prd, qty in new_order.items():
            cart_memory[prd] = cart_memory.get(prd, 0) + qty
        return "Siap kak, sudah saya masukin ke keranjang 😊. Ketik *total* untuk lihat jumlah belanja."

    json_answer = fuzzy_match(msg)
    if json_answer:
        return json_answer

    for product in product_dict:
        if product in msg:
            return f"Iya kak, {product} tersedia. Harga: Rp {product_dict[product]:,}"

    if "total" in msg or "jumlah" in msg:
        if not cart_memory:
            return "Keranjang masih kosong kak 🙂"
        total = 0
        detail = ""
        for p, q in cart_memory.items():
            subtotal = q * product_dict[p]
            total += subtotal
            detail += f"- {p} x{q} = Rp {subtotal:,}\n"
        return (
            f"🛒 *Ringkasan Belanja*\n{detail}\n"
            f"Total: *Rp {total:,}*\n\n"
            f"Silakan transfer ke *BCA 3370869081 a.n Artpedia Store* 😊"
        )

    if "reset" in msg or "hapus keranjang" in msg:
        cart_memory = {}
        return "Keranjang sudah saya kosongkan kak 😊"

    return "Maaf kak, Artoo belum paham maksudnya. Bisa tulis lebih jelas lagi ya 😊"


@app.route("/")
def index():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    req = request.get_json(force=True)
    message = req.get("message", "")
    response = get_smart_answer(message)
    return jsonify({"response": response})

if __name__ == "__main__":
    app.run(debug=True)
