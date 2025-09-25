import re
import sqlite3

# === BAZA OCHILADI ===
conn = sqlite3.connect("kontakt_sms.db")
cur = conn.cursor()

# Kontaktlar jadvali
cur.execute("""
CREATE TABLE IF NOT EXISTS kontaktlar(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    surname TEXT NOT NULL,
    tel TEXT UNIQUE NOT NULL,
    email TEXT
)
""")

# SMS jadvali
cur.execute("""
CREATE TABLE IF NOT EXISTS smslar(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tel TEXT NOT NULL,
    sms TEXT NOT NULL
)
""")
conn.commit()


# === KLASSLAR ===
class Kontakt():
    def __init__(self, name, surname, tel, email):
        self.__name = name
        self.__surname = surname
        self.__tel = tel
        self.__email = email

    def __str__(self):
        return f"{self.__surname} {self.__name}"

    def k_korish(self):
        print(f"\nname: {self.__name}\nsurname: {self.__surname}\ntel: {self.__tel}\nemail: {self.__email}")


class SMS():
    def __init__(self, xabar):
        self.__xabar = xabar

    def __str__(self):
        return self.__xabar


# === ASOSIY FUNKSIYA ===
def barchasi():
    while True:
        print("\n                =====Xush kelibsiz=====")
        k = input("\n1. Kontaktlar ustida amallar \n2. Smslar ustida amallar \n3. Chiqish: ")

        # === Kontaktlar ===
        if k == "1":
            while True:
                print("\n           =====Amaliyotlardan birini tanlang=====")
                kod = input(
                    "\n1. Kontakt qo'shish \n2. Kontakt ko'rish \n3. Kontakt o'chirish \n4. Kontaktlarni tahrirlash \n5. Oldingi menuga qaytish: ")

                # Kontakt qo‘shish
                if kod == "1":
                    name = input("name: ")
                    while not re.match(r"^[a-z0-9_-]{3,15}$", name):
                        print("***** name noto'g'ri kiritildi *****")
                        name = input("name: ")

                    surname = input("surname: ")
                    while not re.match(r"^[A-Z][a-z]{2,14}$", surname):
                        print("***** surname noto'g'ri kiritildi *****")
                        surname = input("surname: ")

                    tel = input("tel: ")
                    while not re.match(r"^[\+]?[(]?[0-9]{3}[)]?[-\s\.]?[0-9]{3}[-\s\.]?[0-9]{4,6}$", tel):
                        print("***** tel noto'g'ri kiritildi *****")
                        tel = input("tel: ")

                    email = input("email: ")
                    while not re.match(r"[^@ \t\r\n]+@[^@ \t\r\n]+\.[^@ \t\r\n]+", email):
                        print("***** email noto'g'ri kiritildi *****")
                        email = input("email: ")

                    cur.execute("INSERT INTO kontaktlar(name, surname, tel, email) VALUES (?,?,?,?)",
                                (name, surname, tel, email))
                    conn.commit()
                    print(" Kontakt qo'shildi")

                # Kontaktlarni ko‘rish
                elif kod == "2":
                    cur.execute("SELECT * FROM kontaktlar")
                    rows = cur.fetchall()
                    if not rows:
                        print("Kontaktlar mavjud emas")
                    else:
                        for r in rows:
                            print(f"\n{r[0]}. {r[1]} {r[2]} | {r[3]} | {r[4]}")

                # Kontakt o‘chirish
                elif kod == "3":
                    cur.execute("SELECT * FROM kontaktlar")
                    rows = cur.fetchall()
                    for r in rows:
                        print(f"{r[0]}. {r[1]} {r[2]} ({r[3]})")

                    index = int(input("O'chirmoqchi bo'lgan kontakt ID sini kiriting: "))
                    cur.execute("DELETE FROM kontaktlar WHERE id=?", (index,))
                    conn.commit()
                    print(" Kontakt o'chirildi")

                # Kontakt tahrirlash
                elif kod == "4":
                    cur.execute("SELECT * FROM kontaktlar")
                    rows = cur.fetchall()
                    for r in rows:
                        print(f"{r[0]}. {r[1]} {r[2]} ({r[3]})")

                    ss = int(input("Qaysi kontaktni tahrirlamoqchisiz (ID): "))
                    y_name = input("y_name: ")
                    y_surname = input("y_surname: ")
                    y_tel = input("y_tel: ")
                    y_email = input("y_email: ")

                    cur.execute("UPDATE kontaktlar SET name=?, surname=?, tel=?, email=? WHERE id=?",
                                (y_name, y_surname, y_tel, y_email, ss))
                    conn.commit()
                    print(" Kontakt tahrirlandi")

                elif kod == "5":
                    break

        # === SMSlar ===
        elif k == "2":
            while True:
                s = input(
                    "\n1. Sms yozish \n2. Smslar tarixini ko'rish \n3. Smslarni o'chirish \n4. Smslarni tahrirlash \n5. Oldingi menuga qaytish: ")

                # Sms yozish
                if s == "1":
                    tel = input("Sms yozmoqchi bo'lgan raqamni kiriting: ")
                    cur.execute("SELECT * FROM kontaktlar WHERE tel=?", (tel,))
                    row = cur.fetchone()
                    if row:
                        while True:
                            sms = input("sms (yoki /chiqish): ")
                            if sms == "/chiqish":
                                break
                            cur.execute("INSERT INTO smslar(tel, sms) VALUES (?,?)", (tel, sms))
                            conn.commit()
                    else:
                        print("Bunday kontakt mavjud emas")

                # Smslarni ko‘rish
                elif s == "2":
                    cur.execute("SELECT * FROM kontaktlar")
                    rows = cur.fetchall()
                    for r in rows:
                        print(f"{r[0]}. {r[1]} {r[2]} ({r[3]})")

                    tanlov = int(input("Qaysi kontakt smslarini ko‘rmoqchisiz (ID): "))
                    cur.execute("SELECT * FROM kontaktlar WHERE id=?", (tanlov,))
                    contact = cur.fetchone()
                    if contact:
                        tel = contact[3]
                        print(f"\n {contact[1]} {contact[2]} ({tel}) ga yuborilgan smslar:\n")
                        cur.execute("SELECT sms FROM smslar WHERE tel=?", (tel,))
                        smslar = cur.fetchall()
                        if smslar:
                            for s in smslar:
                                print("==>", s[0])
                        else:
                            print("Bu kontaktga sms yuborilmagan")
                    else:
                        print("Bunday kontakt mavjud emas")

                # Smsni o‘chirish
                elif s == "3":
                    cur.execute("SELECT * FROM smslar")
                    smslar = cur.fetchall()
                    for sm in smslar:
                        print(f"{sm[0]}. {sm[1]} => {sm[2]}")

                    indexx = int(input("O'chirmoqchi bo'lgan sms ID sini kiriting: "))
                    cur.execute("DELETE FROM smslar WHERE id=?", (indexx,))
                    conn.commit()
                    print(" Sms o‘chirildi")

                # Smsni tahrirlash
                elif s == "4":
                    cur.execute("SELECT * FROM smslar")
                    smslar = cur.fetchall()
                    for sm in smslar:
                        print(f"{sm[0]}. {sm[1]} => {sm[2]}")

                    ff = int(input("Qaysi smsni tahrirlamoqchisiz (ID): "))
                    y_sms = input("Yangi sms: ")
                    cur.execute("UPDATE smslar SET sms=? WHERE id=?", (y_sms, ff))
                    conn.commit()
                    print(" Sms tahrirlandi")

                elif s == "5":
                    break

        elif k == "3":
            print("\n                        =====Tizimdan chiqildi=====")
            conn.close()
            break


barchasi()
