import re
import sqlite3

# === BAZA OCHILADI ===
conn = sqlite3.connect("bankomat.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS cards (
    id  SERIAL,
    nomida TEXT,
    raqam TEXT UNIQUE,
    pinkod TEXT,
    tel TEXT,
    holati TEXT,
    balans REAL DEFAULT 0,
    blocked INTEGER DEFAULT 0
);
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS transactions (
    id SERIAL,
    card_id INTEGER,
    type TEXT,
    amount REAL,
    fee REAL,
    note TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(card_id) REFERENCES cards(id) ON DELETE CASCADE
);
""")
conn.commit()


class Bankomat:
    def __init__(self):
        pass

    # BOSHLANG'ICH NAMUNA MA'LUMOTLARI
    def seed_sample_cards(self):
        samples = [
            ("Ali", "8600123412341111", "1234", "+99890 123 45 11", "active", 100000.0),
            ("Ali", "8600123412342222", "2222", "+99890 123 45 22", "active", 50000.0),
            ("Ali", "8600123412343333", "3333", "+99890 123 45 33", "active", 200000.0),
            # boshqa odamlar ham qo'shishingiz mumkin:
            ("Vali", "8600123412344444", "4444", "+99890 123 45 44", "active", 75000.0),
        ]
        for nomida, raqam, pinkod, tel, holati, balans in samples:
            try:
                cur.execute(
                    "INSERT INTO cards (nomida, raqam, pinkod, tel, holati, balans) VALUES (?,?,?,?,?,?)",
                    (nomida, raqam, pinkod, tel, holati, balans)
                )
            except sqlite3.IntegrityError:
                # raqam mavjud bo'lsa o'tkazib yubor
                pass
        conn.commit()

    # Berilgan ismga tegishli kartalarni chiqarish
    def show_cards_by_name(self, name):
        cur.execute("SELECT id, raqam, pinkod, balans, blocked FROM cards WHERE nomida=?", (name,))
        rows = cur.fetchall()
        if not rows:
            print("Bu ism bo'yicha karta topilmadi.")
            return
        print(f"\n{name} ga tegishli kartalar:")
        for r in rows:
            print(f"ID:{r[0]} | Raqam:{r[1]} | PIN:{r[2]} | Balans:{r[3]:.2f} | Blocked:{r[4]}")

    # Karta qo'shish (interaktiv)
    def add_kar(self):
        nomida = input("Nomida: ").strip()
        raqam = input("Raqam (raqam yoki kartani to'liq yozing): ").strip()
        pinkod = input("Pinkod (raqamlar): ").strip()
        tel = input("Tel: ").strip()
        holati = input("Holati (active/maintenance/...): ").strip()
        try:
            balans = float(input("Balans: ").strip())
        except ValueError:
            balans = 0.0

        try:
            cur.execute(
                "INSERT INTO cards (nomida, raqam, pinkod, tel, holati, balans) VALUES (?,?,?,?,?,?)",
                (nomida, raqam, pinkod, tel, holati, balans)
            )
            conn.commit()
            print("Karta qo'shildi.")
        except sqlite3.IntegrityError:
            print("Bu raqam bilan karta mavjud yoki raqam formati noto'g'ri.")

    # Balansni ko'rish (PIN bilan)
    def balans(self, pin):
        cur.execute("SELECT id, nomida, raqam, balans, blocked FROM cards WHERE pinkod=?", (pin,))
        row = cur.fetchone()
        if not row:
            print("PIN xato yoki karta mavjud emas.")
            return
        if row[4] == 1:
            print("Karta bloklangan.")
            return
        print(f"Nomida: {row[1]} | Raqam: {row[2]} | Balans: {row[3]:.2f} UZS")

    # 50,000 so'm bir martalik yechish (1% komissiya)
    def naqt_pul_50k(self, pin):
        amount = 50000.0
        self._withdraw(pin, amount)

    # Istalgan summa yechish (minimal 2000)
    def naqt_pul_custom(self, pin, wanted):
        if wanted < 2000:
            print("Minimal summa 2000 UZS.")
            return
        self._withdraw(pin, wanted)

    def _withdraw(self, pin, amount):
        cur.execute("SELECT id, balans, blocked FROM cards WHERE pinkod=?", (pin,))
        row = cur.fetchone()
        if not row:
            print("PIN xato yoki karta mavjud emas.")
            return
        card_id, balans, blocked = row
        if blocked == 1:
            print("Karta bloklangan.")
            return
        fee_rate = 0.01
        total = amount * (1 + fee_rate)
        if balans >= total:
            new_bal = balans - total
            try:
                cur.execute("BEGIN")
                cur.execute("UPDATE cards SET balans=? WHERE id=?", (new_bal, card_id))
                cur.execute(
                    "INSERT INTO transactions (card_id, type, amount, fee, note) VALUES (?,?,?,?,?)",
                    (card_id, 'withdraw', amount, amount*fee_rate, 'cash withdrawal')
                )
                conn.commit()
                print(f"{amount:.2f} UZS yechildi. Komissiya: {amount*fee_rate:.2f}. Yangi balans: {new_bal:.2f}")
            except Exception:
                conn.rollback()
                print("Tranzaksiya xatosi.")
        else:
            print("Mablag' yetarli emas.")

    # Hizmatlarga to'lov: elektr, gaz, suv (cashback mavjud)
    def pay_service(self, pin, service, amount):
        cashback_map = {'elektr': 0.03, 'gaz': 0.05, 'suv': 0.07}
        cb = cashback_map.get(service, 0.0)
        cur.execute("SELECT id, balans, blocked FROM cards WHERE pinkod=?", (pin,))
        row = cur.fetchone()
        if not row:
            print("PIN xato yoki karta mavjud emas.")
            return
        card_id, balans, blocked = row
        if blocked == 1:
            print("Karta bloklangan.")
            return
        if amount <= 0:
            print("Noto'g'ri summa.")
            return
        if balans >= amount:
            new_bal = balans - amount + amount * cb
            try:
                cur.execute("BEGIN")
                cur.execute("UPDATE cards SET balans=? WHERE id=?", (new_bal, card_id))
                cur.execute(
                    "INSERT INTO transactions (card_id, type, amount, fee, note) VALUES (?,?,?,?,?)",
                    (card_id, f'pay_{service}', amount, -amount*cb, f'{service} payment, cashback {cb*100}%')
                )
                conn.commit()
                print(f"{service} ga {amount:.2f} UZS to'landi. Cashback: {amount*cb:.2f}. Yangi balans: {new_bal:.2f}")
            except Exception:
                conn.rollback()
                print("Tranzaksiya xatosi.")
        else:
            print("Mablag' yetarli emas.")

    # SMS xabarnomani yoqish (tel format +998 XX XXX XX XX)
    def sms_on(self, pin, tel):
        if not re.fullmatch(r"\+998 ?\d{2} ?\d{3} ?\d{2} ?\d{2}", tel):
            print("Telefon format noto'g'ri. Masalan: +998 90 123 45 67")
            return
        cur.execute("SELECT id FROM cards WHERE pinkod=?", (pin,))
        row = cur.fetchone()
        if not row:
            print("PIN xato yoki karta mavjud emas.")
            return
        card_id = row[0]
        cur.execute("INSERT INTO transactions (card_id, type, amount, fee, note) VALUES (?,?,?,?,?)",
                    (card_id, 'sms_on', 0, 0, f'SMS set to {tel}'))
        cur.execute("UPDATE cards SET tel=? WHERE id=?", (tel, card_id))
        conn.commit()
        print("SMS xabarnoma yoqildi.")

    def sms_off(self, pin):
        cur.execute("SELECT id FROM cards WHERE pinkod=?", (pin,))
        row = cur.fetchone()
        if not row:
            print("PIN xato yoki karta mavjud emas.")
            return
        card_id = row[0]
        cur.execute("UPDATE cards SET tel=NULL WHERE id=?", (card_id,))
        cur.execute("INSERT INTO transactions (card_id, type, amount, fee, note) VALUES (?,?,?,?,?)",
                    (card_id, 'sms_off', 0, 0, 'SMS disabled'))
        conn.commit()
        print("SMS xabarnoma o'chirildi.")

    # Karta bloklash va blokni ochish (bloklash PIN orqali)
    def block_card(self, pin):
        cur.execute("SELECT id, blocked FROM cards WHERE pinkod=?", (pin,))
        row = cur.fetchone()
        if not row:
            print("PIN xato yoki karta mavjud emas.")
            return
        if row[1] == 1:
            print("Karta allaqachon bloklangan.")
            return
        cur.execute("UPDATE cards SET blocked=1 WHERE id=?", (row[0],))
        cur.execute("INSERT INTO transactions (card_id, type, amount, fee, note) VALUES (?,?,?,?,?)",
                    (row[0], 'block', 0, 0, 'card blocked'))
        conn.commit()
        print("Karta bloklandi.")

    def unblock_by_number(self, raqam):
        cur.execute("SELECT id, blocked FROM cards WHERE raqam=?", (raqam,))
        row = cur.fetchone()
        if not row:
            print("Bunday raqamli karta topilmadi.")
            return
        if row[1] == 0:
            print("Karta allaqachon blokdan chiqarilgan.")
            return
        cur.execute("UPDATE cards SET blocked=0 WHERE id=?", (row[0],))
        cur.execute("INSERT INTO transactions (card_id, type, amount, fee, note) VALUES (?,?,?,?,?)",
                    (row[0], 'unblock', 0, 0, 'card unblocked by admin'))
        conn.commit()
        print("Karta blokdan chiqarildi.")

    # Tranzaksiyalar jurnalini ko'rsatish (PIN bilan)
    def show_transactions(self, pin):
        cur.execute("SELECT id FROM cards WHERE pinkod=?", (pin,))
        row = cur.fetchone()
        if not row:
            print("PIN xato yoki karta mavjud emas.")
            return
        card_id = row[0]
        cur.execute("SELECT type, amount, fee, note, created_at FROM transactions WHERE card_id=? ORDER BY created_at DESC",
                    (card_id,))
        rows = cur.fetchall()
        if not rows:
            print("Tranzaksiya topilmadi.")
            return
        for r in rows:
            print(r)

    def hammasi(self):
        while True:
            print("\n1. Rus tili   2. O'zbek tili   3. Ingliz tili   0. Chiqish")
            til = input("Tanlov: ").strip()
            if til == "0":
                break
            if til != "2":
                print("Hozir faqat O'zbek tili (2) qo'llab-quvvatlanadi.")
                continue

            pin = input("PIN-kodni kiriting: ").strip()
            attempts = 0
            card = None
            while attempts < 3:
                cur.execute("SELECT id, nomida, raqam, balans, blocked FROM cards WHERE pinkod=?", (pin,))
                card = cur.fetchone()
                if card and card[4] == 0:
                    break
                attempts += 1
                if attempts >= 3:
                    if card:
                        cur.execute("UPDATE cards SET blocked=1 WHERE id=?", (card[0],))
                        conn.commit()
                        print("PIN 3 marta noto'g'ri kiritildi. Karta bloklandi.")
                    else:
                        print("PIN xato. Urinishlar tugadi.")
                    card = None
                    break
                print("PIN noto'g'ri. Qayta kiriting.")
                pin = input("PIN-kodni kiriting: ").strip()

            if not card:
                continue

            print(f"\nXush kelibsiz {card[1]} | {card[2]}")
            while True:
                print("\n1. Balansni ko'rish\n2. Naqt pul yechish\n3. Kartani bloklash\n4. Xizmatlarga to'lash\n5. SMS on/off\n6. Tranzaksiyalar\n7. Mening barcha kartalarim\n8. Karta qo'shish\n0. Chiqish")
                kod = input("Tanlov: ").strip()
                if kod == "0":
                    break
                if kod == "1":
                    self.balans(pin)
                elif kod == "2":
                    s = input("1) 50,000  2) Boshqa summa\nTanlov: ").strip()
                    if s == "1":
                        self.naqt_pul_50k(pin)
                    else:
                        try:
                            w = float(input("Kerakli summani kiriting: ").strip())
                        except ValueError:
                            print("Noto'g'ri summa.")
                            continue
                        self.naqt_pul_custom(pin, w)
                elif kod == "3":
                    self.block_card(pin)
                elif kod == "4":
                    q = input("1) Elektr  2) Gaz  3) Suv\nTanlov: ").strip()
                    if q == "1":
                        try:
                            amt = float(input("Summa: ").strip())
                        except ValueError:
                            print("Noto'g'ri summa.")
                            continue
                        self.pay_service(pin, "elektr", amt)
                    elif q == "2":
                        try:
                            amt = float(input("Summa: ").strip())
                        except ValueError:
                            print("Noto'g'ri summa.")
                            continue
                        self.pay_service(pin, "gaz", amt)
                    elif q == "3":
                        try:
                            amt = float(input("Summa: ").strip())
                        except ValueError:
                            print("Noto'g'ri summa.")
                            continue
                        self.pay_service(pin, "suv", amt)
                    else:
                        print("Noto'g'ri tanlov.")
                elif kod == "5":
                    on = input("1) SMS yoqish  2) SMS o'chirish\nTanlov: ").strip()
                    if on == "1":
                        tel = input("Telefon (+998 ...): ").strip()
                        self.sms_on(pin, tel)
                    elif on == "2":
                        self.sms_off(pin)
                    else:
                        print("Noto'g'ri tanlov.")
                elif kod == "6":
                    self.show_transactions(pin)
                elif kod == "7":
                    # shu foydalanuvchining barcha kartalarini ko'rsatish
                    cur.execute("SELECT nomida FROM cards WHERE pinkod=?", (pin,))
                    r = cur.fetchone()
                    if r:
                        self.show_cards_by_name(r[0])
                    else:
                        print("Xatolik: foydalanuvchi topilmadi.")
                elif kod == "8":
                    b.add_kar()
                else:
                    print("Noto'g'ri tanlov.")


if __name__ == "__main__":
    b = Bankomat()
    b.seed_sample_cards()
    b.hammasi()
    conn.close()
