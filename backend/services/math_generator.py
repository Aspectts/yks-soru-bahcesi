#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sınırsız Temel Matematik Soru Üreteci (Procedural Generator)
Her konudan temeli güçlendiren, basit, sıfırdan adım adım çözümlü 5 şıklı sorular üretir.
"""

import random
import math
import uuid


def _make_options(correct_val, candidates, fmt=str):
    """Doğru cevap + 4 benzersiz çeldirici ile A-E şıklarını oluşturur."""
    correct_str = fmt(correct_val)
    pool = []
    seen = {correct_str}
    for c in candidates:
        s = fmt(c)
        if s not in seen:
            seen.add(s)
            pool.append(s)
    # Eksik kalırsa rastgele yakın sayılar ekle
    offset = 1
    while len(pool) < 4:
        if isinstance(correct_val, (int, float)) and not isinstance(correct_val, bool):
            for sign in (1, -1):
                cand = correct_val + sign * offset
                s = fmt(cand)
                if s not in seen:
                    seen.add(s)
                    pool.append(s)
                    if len(pool) == 4:
                        break
            offset += 1
        else:
            s = f"Seçenek {len(pool)+1}"
            if s not in seen:
                seen.add(s)
                pool.append(s)

    chosen = [correct_str] + pool[:4]
    random.shuffle(chosen)
    labels = ["A", "B", "C", "D", "E"]
    siklar = [f"{labels[i]}) {chosen[i]}" for i in range(5)]
    cevap = next(s for s in siklar if s.endswith(f") {correct_str}"))
    return siklar, cevap


def gen_temel_kavramlar():
    kind = random.choice(["four_ops", "consecutive", "odd_even"])
    if kind == "four_ops":
        a = random.randint(2, 9)
        b = random.randint(2, 9)
        c = random.randint(1, 15)
        ans = a * b + c - random.randint(1, 6)
        d = a * b + c - ans
        soru = f"{a} · {b} + {c} - {d} işleminin sonucu kaçtır?"
        siklar, cevap = _make_options(ans, [ans + 2, ans - 2, ans + a, ans - 1, a * (b + c) - d])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) İşlem önceliğine göre önce çarpma yapılır: {a} · {b} = {a*b}\n"
            f"2) Ardından toplama ve çıkarma soldan sağa yapılır: {a*b} + {c} - {d} = {ans}\n"
            f"Doğru cevap: {cevap}"
        )
    elif kind == "consecutive":
        n = random.randint(5, 25)
        ans = 3 * n + 3
        soru = f"Ardışık üç doğal sayının toplamı {ans} olduğuna göre, en küçük sayı kaçtır?"
        siklar, cevap = _make_options(n, [n - 1, n + 1, n + 2, n - 2])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) Ardışık üç sayı: x, x+1, x+2 olsun.\n"
            f"2) Toplamları: 3x + 3 = {ans} ⇒ 3x = {ans - 3} ⇒ x = {n}\n"
            f"3) En küçük sayı {n}'dir. Doğru cevap: {cevap}"
        )
    else:
        a = random.randint(2, 12) * 2
        b = random.randint(1, 12) * 2 + 1
        ans = a + b
        soru = f"x = {a} (çift) ve y = {b} (tek) sayıları için x + y toplamı kaçtır?"
        siklar, cevap = _make_options(ans, [ans + 1, ans - 1, ans + 2, ans - 2])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) Çift + Tek = Tek kuralını hatırlayalım.\n"
            f"2) {a} + {b} = {ans} bulunur.\n"
            f"Doğru cevap: {cevap}"
        )
    return soru, siklar, cevap, aciklama


def gen_sayi_basamaklari():
    a = random.randint(1, 9)
    b = random.randint(0, 9)
    if a == b:
        b = (b + 3) % 10
    ab = 10 * a + b
    ba = 10 * b + a
    kind = random.choice(["sum", "diff"])
    if kind == "sum":
        ans = ab + ba
        soru = f"İki basamaklı AB ve BA doğal sayılarında A = {a} ve B = {b} olduğuna göre, AB + BA toplamı kaçtır?"
        siklar, cevap = _make_options(ans, [ans + 11, ans - 11, ans + 9, ans - 9])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) AB = 10A + B = {ab}, BA = 10B + A = {ba}\n"
            f"2) AB + BA = 11·(A + B) = 11·({a} + {b}) = {ans}\n"
            f"Doğru cevap: {cevap}"
        )
    else:
        if a < b:
            a, b = b, a
            ab, ba = ba, ab
        ans = ab - ba
        soru = f"İki basamaklı AB sayısında A - B = {a - b} olduğuna göre, AB - BA farkı kaçtır?"
        siklar, cevap = _make_options(ans, [ans + 9, max(1, ans - 9), 11 * (a - b), 10 * (a - b)])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) AB - BA = (10A + B) - (10B + A) = 9·(A - B)\n"
            f"2) 9 · {a - b} = {ans} bulunur.\n"
            f"Doğru cevap: {cevap}"
        )
    return soru, siklar, cevap, aciklama


def gen_bolme_bolunebilme():
    d = random.choice([3, 4, 5, 9])
    q = random.randint(4, 15)
    r = random.randint(1, d - 1)
    n = d * q + r
    kind = random.choice(["remainder", "div_rule"])
    if kind == "remainder":
        soru = f"{n} sayısının {d} ile bölümünden kalan kaçtır?"
        siklar, cevap = _make_options(r, [0, (r + 1) % d, (r + 2) % d, d - r])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) {n} = {d} · {q} + {r} şeklinde yazılır.\n"
            f"2) Dolayısıyla kalan {r}'dir. Doğru cevap: {cevap}"
        )
    else:
        # 3 veya 9 ile bölünebilme eksik rakam
        a = random.randint(1, 8)
        b = random.randint(1, 8)
        c = (9 - ((a + b) % 9)) % 9
        soru = f"Üç basamaklı {a}{b}x sayısı 9 ile tam bölünebildiğine göre, x rakamı en az kaç olabilir?"
        ans = c
        soru_alt = f"Üç basamaklı {a}{b}x sayısı 9 ile tam bölünebildiğine göre, x rakamı aşağıdakilerden hangisidir? (x ≠ 9)" if c == 0 else soru
        if c == 0:
            soru = f"Üç basamaklı {a}{b}x sayısı 9 ile tam bölünebildiğine göre, x rakamı en az kaçtır?"
        siklar, cevap = _make_options(ans, [1, 2, 4, 5, 7, 8])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) 9 ile bölünebilmesi için rakamlar toplamı 9'un katı olmalıdır.\n"
            f"2) {a} + {b} + x = {a+b} + x, 9'un katı olması için x en az {ans} olmalıdır.\n"
            f"Doğru cevap: {cevap}"
        )
    return soru, siklar, cevap, aciklama


def gen_ebob_ekok():
    g = random.randint(2, 8)
    k1 = random.choice([2, 3, 5])
    k2 = random.choice([3, 4, 7])
    while math.gcd(k1, k2) != 1:
        k2 += 1
    a, b = g * k1, g * k2
    if random.choice([True, False]):
        ans = g
        soru = f"{a} ve {b} sayılarının EBOB'u (En Büyük Ortak Böleni) kaçtır?"
        siklar, cevap = _make_options(ans, [g * 2, g + 1, max(1, g - 1), k1 * k2])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) {a} = {g} · {k1} ve {b} = {g} · {k2}\n"
            f"2) {k1} ve {k2} aralarında asal olduğu için EBOB({a}, {b}) = {g}\n"
            f"Doğru cevap: {cevap}"
        )
    else:
        ans = g * k1 * k2
        soru = f"{a} ve {b} sayılarının EKOK'u (En Küçük Ortak Katı) kaçtır?"
        siklar, cevap = _make_options(ans, [g, a + b, ans // 2, ans + g])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) EBOB({a}, {b}) = {g}\n"
            f"2) EKOK = ({a} · {b}) / {g} = {ans}\n"
            f"Doğru cevap: {cevap}"
        )
    return soru, siklar, cevap, aciklama


def gen_rasyonel():
    d = random.choice([2, 3, 4, 5, 6])
    a = random.randint(1, d - 1)
    b = random.randint(1, d + 2)
    num = a + b
    g = math.gcd(num, d)
    ans_n, ans_d = num // g, d // g
    ans_str = str(ans_n) if ans_d == 1 else f"{ans_n}/{ans_d}"
    soru = f"{a}/{d} + {b}/{d} işleminin en sade sonucu kaçtır?"
    cands = [f"{num+1}/{d}", f"{max(1, num-1)}/{d}", f"{a+b}/{2*d}", f"{a*b}/{d}", f"{ans_n+1}/{ans_d if ans_d>1 else 2}"]
    siklar, cevap = _make_options(ans_str, cands, fmt=str)
    aciklama = (
        f"💡 Sıfırdan Adım Adım Çözüm:\n"
        f"1) Paydalar eşit olduğu için paylar toplanır: ({a} + {b})/{d} = {num}/{d}\n"
        f"2) Sadeleştirirsek: {ans_str}\n"
        f"Doğru cevap: {cevap}"
    )
    return soru, siklar, cevap, aciklama


def gen_basit_esitsizlikler():
    a = random.randint(2, 6)
    b = random.randint(1, 10)
    x_bound = random.randint(2, 9)
    rhs = a * x_bound + b
    soru = f"{a}x + {b} < {rhs} eşitsizliğini sağlayan en büyük x tam sayısı kaçtır?"
    ans = x_bound - 1
    siklar, cevap = _make_options(ans, [x_bound, x_bound + 1, ans - 1, ans - 2])
    aciklama = (
        f"💡 Sıfırdan Adım Adım Çözüm:\n"
        f"1) {a}x < {rhs} - {b} ⇒ {a}x < {rhs - b}\n"
        f"2) x < {x_bound} bulunur.\n"
        f"3) {x_bound}'den küçük en büyük tam sayı {ans}'dir. Doğru cevap: {cevap}"
    )
    return soru, siklar, cevap, aciklama


def gen_mutlak_deger():
    a = random.randint(2, 12)
    b = random.randint(1, 10)
    if random.choice([True, False]):
        ans = abs(-a) + abs(b - a - 3)
        soru = f"|-{a}| + |{b} - {a + 3}| işleminin sonucu kaçtır?"
        siklar, cevap = _make_options(ans, [ans + 2, abs(-a) - abs(b - a - 3), ans - 2, a + b])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) |-{a}| = {a}\n"
            f"2) |{b} - {a+3}| = |{b - a - 3}| = {abs(b - a - 3)}\n"
            f"3) Toplam = {a} + {abs(b - a - 3)} = {ans}. Doğru cevap: {cevap}"
        )
    else:
        c = random.randint(2, 9)
        # |x - a| = c -> kökler toplamı = 2a
        ans = 2 * a
        soru = f"|x - {a}| = {c} denklemini sağlayan x değerlerinin toplamı kaçtır?"
        siklar, cevap = _make_options(ans, [a, 0, c * 2, a + c, ans + 2])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) x - {a} = {c} ⇒ x = {a + c}\n"
            f"2) x - {a} = -{c} ⇒ x = {a - c}\n"
            f"3) Toplamları: ({a + c}) + ({a - c}) = {ans}. Doğru cevap: {cevap}"
        )
    return soru, siklar, cevap, aciklama


def gen_uslu_sayilar():
    base = random.choice([2, 3, 5])
    e1 = random.randint(2, 5)
    e2 = random.randint(1, 4)
    if random.choice([True, False]):
        ans_exp = e1 + e2
        ans = f"{base}^{ans_exp}"
        soru = f"{base}^{e1} · {base}^{e2} işleminin sonucu aşağıdakilerden hangisidir?"
        siklar, cevap = _make_options(ans, [f"{base}^{e1*e2}", f"{base}^{ans_exp+1}", f"{base}^{abs(e1-e2)+1}", f"{base*2}^{ans_exp}"], fmt=str)
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) Tabanlar aynıyken çarpma işleminde üsler toplanır.\n"
            f"2) {base}^{e1} · {base}^{e2} = {base}^({e1}+{e2}) = {ans}\n"
            f"Doğru cevap: {cevap}"
        )
    else:
        ans = base ** e1 + (base + 1) ** 0
        soru = f"{base}^{e1} + {base + 1}⁰ işleminin sonucu kaçtır?"
        siklar, cevap = _make_options(ans, [base ** e1, base ** e1 + base + 1, ans + 2, ans - 2])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) {base}^{e1} = {base**e1}\n"
            f"2) Sıfırdan farklı her sayının 0. kuvveti 1'dir: {base+1}⁰ = 1\n"
            f"3) Toplam = {base**e1} + 1 = {ans}. Doğru cevap: {cevap}"
        )
    return soru, siklar, cevap, aciklama


def gen_koklu_sayilar():
    a = random.randint(2, 9)
    b = random.randint(2, 9)
    while b == a:
        b = random.randint(2, 9)
    ans = a + b
    soru = f"√{a*a} + √{b*b} işleminin sonucu kaçtır?"
    siklar, cevap = _make_options(ans, [a * b, abs(a - b), ans + 2, ans - 1])
    aciklama = (
        f"💡 Sıfırdan Adım Adım Çözüm:\n"
        f"1) √{a*a} = {a} ve √{b*b} = {b}\n"
        f"2) {a} + {b} = {ans}. Doğru cevap: {cevap}"
    )
    return soru, siklar, cevap, aciklama


def gen_carpanlara_ayirma():
    a = random.randint(2, 9)
    b = random.randint(1, a - 1)
    kind = random.choice(["two_sq", "square_sum"])
    if kind == "two_sq":
        ans = (a - b) * (a + b)
        soru = f"{a}² - {b}² işleminin sonucu kaçtır?"
        siklar, cevap = _make_options(ans, [(a - b) ** 2, a - b, ans + 2, ans - 2])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) İki kare farkı özdeşliği: a² - b² = (a - b)(a + b)\n"
            f"2) ({a} - {b})({a} + {b}) = {a - b} · {a + b} = {ans}\n"
            f"Doğru cevap: {cevap}"
        )
    else:
        x_val = random.randint(2, 7)
        ans = (x_val + b) ** 2
        soru = f"x = {x_val} için x² + {2*b}x + {b*b} ifadesinin değeri kaçtır?"
        siklar, cevap = _make_options(ans, [x_val**2 + b**2, ans + b, ans - b, (x_val - b)**2])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) x² + {2*b}x + {b*b} = (x + {b})² tam kare ifadesidir.\n"
            f"2) ({x_val} + {b})² = {x_val + b}² = {ans}\n"
            f"Doğru cevap: {cevap}"
        )
    return soru, siklar, cevap, aciklama


def gen_birinci_derece_denklemler():
    a = random.randint(2, 7)
    x = random.randint(2, 12)
    b = random.randint(1, 15)
    rhs = a * x + b
    soru = f"{a}x + {b} = {rhs} denklemini sağlayan x değeri kaçtır?"
    siklar, cevap = _make_options(x, [x + 1, x - 1, x + 2, max(1, x - 2)])
    aciklama = (
        f"💡 Sıfırdan Adım Adım Çözüm:\n"
        f"1) {b} sayısını karşıya eksi olarak atalım: {a}x = {rhs} - {b} = {rhs - b}\n"
        f"2) Her iki tarafı {a}'ya bölelim: x = {rhs - b} / {a} = {x}\n"
        f"Doğru cevap: {cevap}"
    )
    return soru, siklar, cevap, aciklama


def gen_oran_oranti():
    k = random.randint(2, 7)
    a = random.randint(2, 5)
    b = random.randint(3, 7)
    while math.gcd(a, b) != 1:
        b += 1
    ans = b * k
    soru = f"x / y = {a} / {b} ve x = {a * k} olduğuna göre, y kaçtır?"
    siklar, cevap = _make_options(ans, [a * k, ans + k, max(1, ans - k), ans + 2])
    aciklama = (
        f"💡 Sıfırdan Adım Adım Çözüm:\n"
        f"1) x = {a}k ve y = {b}k yazabiliriz.\n"
        f"2) {a}k = {a*k} ⇒ k = {k}\n"
        f"3) y = {b} · {k} = {ans}. Doğru cevap: {cevap}"
    )
    return soru, siklar, cevap, aciklama


def gen_problemler():
    kind = random.choice(["yas", "yuzde", "hiz"])
    if kind == "yas":
        fark = random.randint(3, 12)
        kucuk = random.randint(8, 20)
        buyuk = kucuk + fark
        toplam = kucuk + buyuk
        soru = f"İki kardeşin yaşları toplamı {toplam}, yaşları farkı {fark} olduğuna göre, küçük kardeş kaç yaşındadır?"
        siklar, cevap = _make_options(kucuk, [buyuk, kucuk + 1, kucuk - 1, kucuk + 2])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) Küçük kardeş x, büyük kardeş x + {fark} yaşında olsun.\n"
            f"2) x + (x + {fark}) = {toplam} ⇒ 2x = {toplam - fark} ⇒ x = {kucuk}\n"
            f"Doğru cevap: {cevap}"
        )
    elif kind == "yuzde":
        pct = random.choice([10, 20, 25, 30, 40, 50])
        base = random.choice([100, 120, 160, 200, 300, 400])
        ans = (base * pct) // 100
        soru = f"{base} sayısının %{pct}'i kaçtır?"
        siklar, cevap = _make_options(ans, [ans + 10, max(5, ans - 10), base - ans, ans * 2])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) {base} · ({pct}/100) = {ans} bulunur.\n"
            f"Doğru cevap: {cevap}"
        )
    else:
        v = random.choice([60, 70, 80, 90, 100])
        t = random.randint(2, 5)
        ans = v * t
        soru = f"Saatteki hızı {v} km olan bir araç {t} saatte kaç km yol alır?"
        siklar, cevap = _make_options(ans, [ans + v, ans - v, ans + 20, v + t])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) Yol = Hız × Zaman = {v} · {t} = {ans} km.\n"
            f"Doğru cevap: {cevap}"
        )
    return soru, siklar, cevap, aciklama


def gen_kumeler():
    s_a = random.randint(8, 18)
    s_b = random.randint(8, 18)
    kesisim = random.randint(2, min(s_a, s_b) - 1)
    ans = s_a + s_b - kesisim
    soru = f"s(A) = {s_a}, s(B) = {s_b} ve s(A ∩ B) = {kesisim} olduğuna göre, s(A ∪ B) kaçtır?"
    siklar, cevap = _make_options(ans, [s_a + s_b, s_a + s_b + kesisim, ans - 2, ans + 2])
    aciklama = (
        f"💡 Sıfırdan Adım Adım Çözüm:\n"
        f"1) Formül: s(A ∪ B) = s(A) + s(B) - s(A ∩ B)\n"
        f"2) {s_a} + {s_b} - {kesisim} = {ans}. Doğru cevap: {cevap}"
    )
    return soru, siklar, cevap, aciklama


def gen_mantik():
    p = random.choice([0, 1])
    q = random.choice([0, 1])
    op = random.choice(["∧", "∨", "⇒"])
    if op == "∧":
        ans = p & q
        kural = "VE (∧) bağlacında ikisi de 1 ise sonuç 1, aksi halde 0'dır."
    elif op == "∨":
        ans = p | q
        kural = "VEYA (∨) bağlacında en az biri 1 ise sonuç 1, ikisi de 0 ise 0'dır."
    else:
        ans = 0 if (p == 1 and q == 0) else 1
        kural = "İSE (⇒) bağlacında sadece 1 ⇒ 0 = 0 olur, diğer tüm durumlarda 1'dir."
    r = random.choice([0, 1])
    ans2 = ans ^ r  # basit bir ek işlem olmasın, doğrudan 1, 0, p, q gibi seçenekler yerine sayısal veya klasik:
    soru = f"p ≡ {p} ve q ≡ {q} doğruluk değerleri için (p {op} q) bileşik önermesinin doğruluk değeri aşağıdakilerden hangisine denktir?"
    # 5 benzersiz şık için özel şıklar:
    opts_map = ["0", "1", "p' ∧ p (çelişki)", "p ∨ p' (totoloji)", "Belirsiz"]
    # Aslında daha temiz: iki ifade toplamı soralım! (p ∧ q) + (p ∨ q)
    v1 = p & q
    v2 = p | q
    v3 = 0 if (p == 1 and q == 0) else 1
    tot = v1 + v2 + v3
    soru = f"p ≡ {p} ve q ≡ {q} olmak üzere; (p ∧ q) + (p ∨ q) + (p ⇒ q) toplamının sayısal değeri kaçtır?"
    siklar, cevap = _make_options(tot, [0, 1, 2, 3, 4])
    aciklama = (
        f"💡 Sıfırdan Adım Adım Çözüm:\n"
        f"1) p ∧ q ≡ {v1}\n"
        f"2) p ∨ q ≡ {v2}\n"
        f"3) p ⇒ q ≡ {v3}\n"
        f"4) Toplam = {v1} + {v2} + {v3} = {tot}. Doğru cevap: {cevap}"
    )
    return soru, siklar, cevap, aciklama


def gen_fonksiyonlar():
    a = random.randint(2, 6)
    b = random.randint(1, 9)
    x = random.randint(2, 8)
    ans = a * x + b
    soru = f"f(x) = {a}x + {b} fonksiyonu veriliyor. Buna göre, f({x}) değeri kaçtır?"
    siklar, cevap = _make_options(ans, [ans + a, ans - b, a * x - b, ans + 2])
    aciklama = (
        f"💡 Sıfırdan Adım Adım Çözüm:\n"
        f"1) Fonksiyonda x gördüğümüz yere {x} yazalım.\n"
        f"2) f({x}) = {a}·{x} + {b} = {a*x} + {b} = {ans}\n"
        f"Doğru cevap: {cevap}"
    )
    return soru, siklar, cevap, aciklama


def gen_veri_istatistik():
    base = random.randint(5, 15)
    nums = [base, base + 2, base + 4, base + 6, base + 8]
    ans = base + 4
    random.shuffle(nums)
    nums_str = ", ".join(map(str, nums))
    soru = f"{nums_str} veri grubunun aritmetik ortalaması kaçtır?"
    siklar, cevap = _make_options(ans, [ans - 2, ans + 2, ans - 1, ans + 1])
    aciklama = (
        f"💡 Sıfırdan Adım Adım Çözüm:\n"
        f"1) Tüm verilerin toplamı: {sum(nums)}\n"
        f"2) Veri sayısı 5 olduğu için ortalama = {sum(nums)} / 5 = {ans}\n"
        f"Doğru cevap: {cevap}"
    )
    return soru, siklar, cevap, aciklama


def gen_perm_komb():
    n = random.randint(4, 7)
    r = random.choice([2, 3])
    if random.choice([True, False]):
        ans = math.comb(n, r)
        soru = f"{n} kişilik bir gruptan {r} kişilik bir ekip kaç farklı şekilde seçilebilir? (C({n},{r}))"
        siklar, cevap = _make_options(ans, [math.perm(n, r), ans + n, max(1, ans - 2), n * r])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) Seçim işlemi kombinasyondur: C({n}, {r}) = {n}! / ({r}! · {n-r}!)\n"
            f"2) Sonuç = {ans}. Doğru cevap: {cevap}"
        )
    else:
        k = random.randint(3, 5)
        ans = math.factorial(k)
        soru = f"{k} farklı kitap bir rafa yan yana kaç farklı şekilde sıralanabilir?"
        siklar, cevap = _make_options(ans, [k * 2, ans // 2, ans + k, k ** 2])
        aciklama = (
            f"💡 Sıfırdan Adım Adım Çözüm:\n"
            f"1) {k} farklı nesne {k}! farklı şekilde sıralanır.\n"
            f"2) {k}! = {ans}. Doğru cevap: {cevap}"
        )
    return soru, siklar, cevap, aciklama


def gen_olasilik():
    red = random.randint(2, 6)
    blue = random.randint(3, 7)
    tot = red + blue
    g = math.gcd(red, tot)
    ans_str = f"{red//g}/{tot//g}"
    soru = f"Bir torbada {red} kırmızı ve {blue} mavi top vardır. Rastgele çekilen bir topun kırmızı olma olasılığı kaçtır?"
    cands = [f"{blue}/{tot}", f"{red}/{blue}", f"1/{tot}", f"{max(1, red-1)}/{tot}"]
    siklar, cevap = _make_options(ans_str, cands, fmt=str)
    aciklama = (
        f"💡 Sıfırdan Adım Adım Çözüm:\n"
        f"1) Toplam top sayısı = {red} + {blue} = {tot}\n"
        f"2) Kırmızı olma olasılığı = {red} / {tot} = {ans_str}\n"
        f"Doğru cevap: {cevap}"
    )
    return soru, siklar, cevap, aciklama


def gen_ikinci_derece():
    r1 = random.randint(1, 6)
    r2 = random.randint(2, 7)
    b = -(r1 + r2)
    c = r1 * r2
    ans = r1 + r2
    soru = f"x² - {ans}x + {c} = 0 ikinci dereceden denkleminin kökler toplamı kaçtır?"
    siklar, cevap = _make_options(ans, [-ans, c, r1 * 2, ans + 1])
    aciklama = (
        f"💡 Sıfırdan Adım Adım Çözüm:\n"
        f"1) ax² + bx + c = 0 denkleminde kökler toplamı x₁ + x₂ = -b/a'dır.\n"
        f"2) -({b}) / 1 = {ans}. Doğru cevap: {cevap}"
    )
    return soru, siklar, cevap, aciklama


def gen_polinomlar():
    a = random.randint(1, 4)
    b = random.randint(1, 6)
    c = random.randint(1, 9)
    x = random.choice([1, 2, -1])
    ans = a * (x ** 2) + b * x + c
    soru = f"P(x) = {a}x² + {b}x + {c} polinomu veriliyor. Buna göre, P({x}) kaçtır?"
    siklar, cevap = _make_options(ans, [ans + 2, ans - 2, a + b + c + 3, ans + 4])
    aciklama = (
        f"💡 Sıfırdan Adım Adım Çözüm:\n"
        f"1) x yerine {x} yazalım: P({x}) = {a}·({x})² + {b}·({x}) + {c}\n"
        f"2) P({x}) = {a*(x**2)} + {b*x} + {c} = {ans}\n"
        f"Doğru cevap: {cevap}"
    )
    return soru, siklar, cevap, aciklama


TOPIC_GENERATORS = [
    ("temel", gen_temel_kavramlar, "1. Temel Kavramlar & Sayı Kümeleri"),
    ("basamak", gen_sayi_basamaklari, "2. Sayı Basamakları"),
    ("bolme", gen_bolme_bolunebilme, "3. Bölme ve Bölünebilme"),
    ("ebob", gen_ebob_ekok, "4. EBOB - EKOK"),
    ("rasyonel", gen_rasyonel, "5. Rasyonel Sayılar"),
    ("esitsizlik", gen_basit_esitsizlikler, "6. Basit Eşitsizlikler"),
    ("mutlak", gen_mutlak_deger, "7. Mutlak Değer"),
    ("uslu", gen_uslu_sayilar, "8. Üslü Sayılar"),
    ("koklu", gen_koklu_sayilar, "9. Köklü Sayılar"),
    ("carpan", gen_carpanlara_ayirma, "10. Çarpanlara Ayırma"),
    ("denklem", gen_birinci_derece_denklemler, "11. Birinci Dereceden Denklemler"),
    ("oran", gen_oran_oranti, "12. Oran - Orantı ve Problemler"),
    ("problem", gen_problemler, "13. Problemler"),
    ("kume", gen_kumeler, "14. Kümeler"),
    ("mantik", gen_mantik, "15. Mantık"),
    ("fonksiyon", gen_fonksiyonlar, "16. Fonksiyonlar"),
    ("veri", gen_veri_istatistik, "17. Veri - İstatistik"),
    ("permutasyon", gen_perm_komb, "18. Sayma, Permütasyon ve Kombinasyon"),
    ("olasilik", gen_olasilik, "19. Olasılık"),
    ("ikinci", gen_ikinci_derece, "20. İkinci Dereceden Denklemler"),
    ("polinom", gen_polinomlar, "21. Polinomlar"),
]


def _pick_generator(topic_name: str):
    low = (topic_name or "").lower()
    for key, fn, default_name in TOPIC_GENERATORS:
        if key in low:
            return fn, topic_name or default_name
    # Karma temel matematik seçimi
    _, fn, default_name = random.choice(TOPIC_GENERATORS[:12])
    return fn, default_name


def generate_basic_questions(topic_name: str = None, count: int = 10, topic_id: int = None, subject_id: int = 1):
    """Belirtilen konu (veya karma tüm konular) için belirtilen sayıda benzersiz temel soru üretir."""
    questions = []
    seen_texts = set()
    attempts = 0
    while len(questions) < count and attempts < count * 8:
        attempts += 1
        if not topic_name:
            _, fn, tname = random.choice(TOPIC_GENERATORS)
        else:
            fn, tname = _pick_generator(topic_name)
        soru, siklar, cevap, aciklama = fn()
        if soru in seen_texts:
            continue
        seen_texts.add(soru)
        questions.append({
            "id": f"dyn_temel_{uuid.uuid4().hex[:10]}",
            "subject_id": subject_id,
            "topic_id": topic_id or 0,
            "topic_name": tname,
            "question_text": soru,
            "question_image": None,
            "options": siklar,
            "correct_option": cevap,
            "explanation": aciklama,
            "difficulty": "Temel",
            "source": "Dinamik Temel Matematik Üreteci ♾️",
        })
    return questions
