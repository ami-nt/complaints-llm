import json
import random
import re
from collections import Counter
from pathlib import Path

SEED, N_TRAIN, N_VAL = 13, 1000, 200
GENERATOR = "phrase banks written with Claude (LLM), combined by generate_synthetic.py (seed 13)"

LANG_P = {"ru": 0.45, "kz": 0.35, "mixed": 0.20}
CATEGORIES = ["food_grocery", "clothing_shoes", "kids_toys", "electronics", "beauty_health",
              "home_kitchen", "books_stationery", "other"]
REQUEST_P = {
    "damaged": {"refund": .30, "replacement": .25, "compensation": .12, "apology_explanation": .10, "unspecified": .23},
    "wrong_item": {"refund": .25, "replacement": .35, "compensation": .10, "apology_explanation": .10, "unspecified": .20},
    "late": {"delivery": .30, "refund": .15, "cancel": .15, "compensation": .10, "apology_explanation": .10, "unspecified": .20},
}
SHOPS = ["Kaspi", "Wildberries", "Ozon", "AliExpress", "Temu"]

RU_NOUNS = {
    "electronics": [("телефон", "телефон", "m"), ("наушники", "наушники", "pl"), ("зарядка", "зарядку", "f"),
                    ("чайник", "чайник", "m"), ("фен", "фен", "m"), ("планшет", "планшет", "m"),
                    ("ноутбук", "ноутбук", "m"), ("телевизор", "телевизор", "m"), ("колонка", "колонку", "f"),
                    ("смарт-часы", "смарт-часы", "pl"), ("пылесос", "пылесос", "m"), ("микроволновка", "микроволновку", "f")],
    "clothing_shoes": [("куртка", "куртку", "f"), ("кроссовки", "кроссовки", "pl"), ("платье", "платье", "n"),
                       ("джинсы", "джинсы", "pl"), ("сумка", "сумку", "f"), ("ботинки", "ботинки", "pl"),
                       ("футболка", "футболку", "f"), ("пальто", "пальто", "n"), ("свитер", "свитер", "m"),
                       ("рубашка", "рубашку", "f")],
    "food_grocery": [("молоко", "молоко", "n"), ("мясо", "мясо", "n"), ("торт", "торт", "m"), ("сок", "сок", "m"),
                     ("фрукты", "фрукты", "pl"), ("йогурт", "йогурт", "m"), ("курица", "курицу", "f"),
                     ("сыр", "сыр", "m"), ("колбаса", "колбасу", "f"), ("детское питание", "детское питание", "n")],
    "kids_toys": [("конструктор", "конструктор", "m"), ("кукла", "куклу", "f"), ("коляска", "коляску", "f"),
                  ("игрушка", "игрушку", "f"), ("машинка", "машинку", "f"), ("детский велосипед", "детский велосипед", "m"),
                  ("детский стульчик", "детский стульчик", "m"), ("манеж", "манеж", "m")],
    "beauty_health": [("крем", "крем", "m"), ("духи", "духи", "pl"), ("шампунь", "шампунь", "m"),
                      ("лосьон", "лосьон", "m"), ("гель для душа", "гель для душа", "m"),
                      ("сыворотка", "сыворотку", "f"), ("тоник", "тоник", "m"), ("бальзам для волос", "бальзам для волос", "m")],
    "home_kitchen": [("кастрюля", "кастрюлю", "f"), ("сковорода", "сковороду", "f"), ("тарелки", "тарелки", "pl"),
                     ("полка", "полку", "f"), ("стул", "стул", "m"), ("зеркало", "зеркало", "n"), ("ваза", "вазу", "f"),
                     ("кружки", "кружки", "pl"), ("стол", "стол", "m")],
    "books_stationery": [("книга", "книгу", "f"), ("тетради", "тетради", "pl"), ("ежедневник", "ежедневник", "m"),
                         ("учебник", "учебник", "m"), ("альбом для рисования", "альбом для рисования", "m")],
    "other": [("корм для кошки", "корм для кошки", "m"), ("цветы", "цветы", "pl"), ("шины", "шины", "pl"),
              ("автомобильные коврики", "автомобильные коврики", "pl"), ("аквариум", "аквариум", "m"),
              ("палатка", "палатку", "f"), ("гантели", "гантели", "pl")],
}
RU_FORMS = {
    "arrived": {"m": "пришёл", "f": "пришла", "n": "пришло", "pl": "пришли"},
    "broken": {"m": "сломан", "f": "сломана", "n": "сломано", "pl": "сломаны"},
    "damaged": {"m": "повреждён", "f": "повреждена", "n": "повреждено", "pl": "повреждены"},
    "torn": {"m": "порван", "f": "порвана", "n": "порвано", "pl": "порваны"},
    "spoiled": {"m": "испорчен", "f": "испорчена", "n": "испорчено", "pl": "испорчены"},
    "expired": {"m": "просроченный", "f": "просроченная", "n": "просроченное", "pl": "просроченные"},
    "dirty": {"m": "грязный", "f": "грязная", "n": "грязное", "pl": "грязные"},
    "wet": {"m": "мокрый", "f": "мокрая", "n": "мокрое", "pl": "мокрые"},
    "that": {"m": "тот", "f": "та", "n": "то", "pl": "те"},
    "leaked": {"m": "вытек", "f": "вытекла", "n": "вытекло", "pl": "вытекли"},
    "should": {"m": "должен был", "f": "должна была", "n": "должно было", "pl": "должны были"},
}

RU_SPEAKER = [{"Opened": "Открыла", "Ordered": "Заказала", "ordered": "заказывала", "Did": "Делала"},
              {"Opened": "Открыл", "Ordered": "Заказал", "ordered": "заказывал", "Did": "Делал"}]

RU_PRODUCT = {
    "damaged": {
        "electronics": ["{N} {arrived} {broken}, не включается.", "{N} {arrived} с трещиной на корпусе.",
                        "{N} не работает с первого дня, брак.", "Коробка смята, {n} {broken}.",
                        "{Opened} посылку, а {n} {broken}."],
        "clothing_shoes": ["{N} {arrived} {torn}.", "{N} {arrived} {dirty} и в пятнах.", "{N} {arrived} с дыркой.",
                           "{N} {arrived} с браком: торчат нитки, есть дырка."],
        "food_grocery": ["{N} {arrived} {spoiled}.", "{N} {arrived} {expired}.",
                         "{N} {arrived} с истёкшим сроком годности.", "Привезли {a}, а {n} {spoiled}, есть невозможно."],
        "kids_toys": ["{N} {arrived} {broken}.", "{N} {arrived} {damaged}, ребёнку дарить стыдно.",
                      "Коробка порвана, {n} {broken}."],
        "beauty_health": ["{N} {arrived} {damaged}.", "{N} {arrived} {expired}.", "Флакон разбит, {n} {leaked}."],
        "home_kitchen": ["{N} {arrived} {broken}.", "{N} {arrived} с трещиной.", "{N} {arrived} {damaged}, пользоваться нельзя."],
        "books_stationery": ["{N} {arrived} {torn}.", "{N} {arrived} {wet}.", "{N} {arrived} {damaged}."],
        "other": ["{N} {arrived} {damaged}.", "{N} {arrived} в ужасном состоянии."],
    },
    "wrong_item": {
        "*": ["{Ordered} {a}, а пришло совсем другое.", "{Arrived} не {that} {n}, что я {ordered}.",
              "{N} не соответствует описанию на сайте.", "{Ordered} {a}, а в коробке оказался чужой заказ.",
              "Пришла только часть заказа, {a} не положили."],
        "clothing_shoes": ["{N} {arrived} не того размера.", "{N} {arrived} другого цвета, не как на фото."],
        "electronics": ["{N} {arrived} другой модели.", "{N} {arrived} другого цвета."],
        "kids_toys": ["{N} {arrived} другого цвета."],
        "home_kitchen": ["{N} {arrived} другого цвета."],
    },
    "late": {
        "*": ["{N} до сих пор не {arrived}.", "Жду {a} уже две недели.",
              "{N} {should} прийти в понедельник, но так и не {arrived}.", "{N} {arrived} на неделю позже обещанного."],
    },
}
RU_UNKNOWN = {
    "damaged": ["Заказ пришёл в ужасном состоянии, всё разбито.", "Товар пришёл сломанным.",
                "{Opened} посылку, а там всё поломано.", "Товар бракованный, пользоваться невозможно.",
                "Всё пришло мятое и испорченное.", "Получили заказ, а товар повреждён."],
    "wrong_item": ["Прислали совсем не то, что я {ordered}.", "Пришёл не тот товар.", "В посылке оказался чужой заказ.",
                   "Перепутали заказ, привезли другое.", "Половины товаров в заказе не хватает.",
                   "Товар не соответствует описанию."],
    "late": ["Заказ должен был прийти неделю назад, до сих пор жду.", "Доставку переносили уже три раза.",
             "Посылка потерялась, заказ так и не доставили.", "Курьер так и не приехал.",
             "Обещали доставить за два дня, прошло уже две недели.", "Заказ висит в статусе «в пути» уже месяц.",
             "Заказ до сих пор не пришёл."],
}
RU_REQUEST = {
    "refund": ["Верните деньги.", "Хочу вернуть деньги.", "Требую возврат средств.", "Оформите возврат денег, пожалуйста."],
    "replacement": ["Замените, пожалуйста.", "Хочу обмен.", "Пришлите нормальный товар.", "Требую замену."],
    "delivery": ["Когда привезут?", "Где мой заказ?", "Доставьте наконец заказ!", "Скажите, когда будет доставка?"],
    "compensation": ["Хочу хотя бы скидку.", "Компенсируйте часть стоимости.", "Дайте бонусы за неудобства.",
                     "Верните хотя бы часть денег."],
    "cancel": ["Отмените заказ.", "Хочу отменить заказ.", "Отменяйте, мне уже не нужно."],
    "apology_explanation": ["Объясните, что происходит?", "Разберитесь, пожалуйста.", "Примите меры.", "Хотя бы извинитесь."],
}
RU_VENT = ["Больше не буду здесь заказывать.", "Не рекомендую.", "Очень разочарована.", "Ужасный сервис.",
           "Очень разочарован."]
RU_TITLE = ["Ужас", "Кошмар", "Разочарование", "Не рекомендую", "Отвратительно", "Плохой сервис", "Очень плохо", "Безобразие"]
RU_GREET = ["Здравствуйте.", "Добрый день."]
RU_SHOP_OPENER = ["{Ordered} на {shop}.", "{Did} заказ через приложение {shop}.", "Пишу уже не первый раз."]
RU_EXTRA = {"order_id": "Номер заказа <ORDER_ID>.", "courier": "Курьер <NAME> не отвечает на звонки.",
            "box_ok": "Коробка помята, но сам товар целый."}

KK_NOUNS = {
    "electronics": ["телефон", "құлаққап", "зарядтағыш", "шәйнек", "фен", "планшет", "ноутбук", "теледидар",
                    "колонка", "смарт-сағат", "шаңсорғыш", "микротолқынды пеш"],
    "clothing_shoes": ["күрте", "кроссовка", "көйлек", "джинсы", "сөмке", "етік", "футболка", "пальто", "свитер", "жейде"],
    "food_grocery": ["сүт", "ет", "торт", "шырын", "жеміс", "йогурт", "тауық еті", "ірімшік", "шұжық", "балалар тағамы"],
    "kids_toys": ["конструктор", "қуыршақ", "балалар арбасы", "ойыншық", "ойыншық машина", "балалар велосипеді",
                  "балалар орындығы"],
    "beauty_health": ["крем", "әтір", "сусабын", "лосьон", "душ гелі", "шаш бальзамы", "тоник"],
    "home_kitchen": ["кастрюль", "таба", "тәрелке", "сөре", "орындық", "айна", "ваза", "кесе", "үстел"],
    "books_stationery": ["кітап", "дәптер", "күнделік", "оқулық", "сурет альбомы"],
    "other": ["мысық жемі", "гүл", "көлік дөңгелегі", "көлік кілемшесі", "аквариум", "шатыр", "гантель"],
}
KK_PRODUCT = {
    "damaged": {
        "electronics": ["{K} сынып келді, қосылмайды.", "{K} корпусы жарылып келді.", "{K} бірінші күннен істемейді, ақаулы.",
                        "Қорап мыжылған, {k} сынған.", "Сәлемдемені ашсам, {k} сынған."],
        "clothing_shoes": ["{K} жыртылып келді.", "{K} кір, дақтары бар.", "{K} тесік болып келді.",
                           "{K} ақаулы, жіптері шығып тұр."],
        "food_grocery": ["{K} бұзылып келді.", "{K} мерзімі өтіп кеткен.", "{K} сасып кеткен, жеуге болмайды."],
        "kids_toys": ["{K} сынып келді.", "{K} зақымдалып келді, балаға сыйлауға ұят.", "Қорап жыртылған, {k} сынған."],
        "beauty_health": ["{K} төгіліп кеткен.", "{K} мерзімі өтіп кеткен.", "Флаконы сынып, {k} төгілген."],
        "home_kitchen": ["{K} сынып келді.", "{K} жарылып келді.", "{K} зақымдалып келді."],
        "books_stationery": ["{K} жыртылып келді.", "{K} су болып келді.", "{K} зақымдалып келді."],
        "other": ["{K} зақымдалып келді.", "{K} өте нашар күйде келді."],
    },
    "wrong_item": {
        "*": ["{K} сатып алдым, бірақ мүлдем басқа тауар келді.", "Келген {k} суреттегідей емес.",
              "{K} сипаттамаға сәйкес келмейді.", "Тапсырыстың бір бөлігі ғана келді, {k} салынбаған."],
        "clothing_shoes": ["{K} өлшемі сәйкес келмейді, басқа өлшем жіберген.", "{K} басқа түсті болып келді."],
        "electronics": ["{K} басқа модель болып келді.", "{K} басқа түсті болып келді."],
        "kids_toys": ["{K} басқа түсті болып келді."],
        "home_kitchen": ["{K} басқа түсті болып келді."],
    },
    "late": {
        "*": ["{K} әлі күнге дейін келген жоқ.", "{K} екі аптадан бері келмей жатыр.",
              "{K} уәде етілген күннен бір апта кеш келді.", "{K} дүйсенбіде келуі керек еді, әлі жоқ."],
    },
}
KK_UNKNOWN = {
    "damaged": ["Тауар сынып келді.", "Тауар зақымдалған күйде келді.", "Қорапты ашсам, бәрі сынған.",
                "Тауар ақаулы, қолдануға болмайды.", "Бәрі мыжылып, бүлініп келді.", "Тауар бұзылып келді."],
    "wrong_item": ["Мүлдем басқа тауар келді.", "Тапсырысымды шатастырып, басқа нәрсе әкелді.",
                   "Қорапта басқа біреудің тапсырысы болды.", "Тапсырыстың жартысы ғана келді.",
                   "Тауар сипаттамаға сәйкес емес.", "Тапсырыс бергенім басқа, келгені басқа."],
    "late": ["Тапсырысым екі аптадан бері келмей жатыр.", "Жеткізу күнін үш рет ауыстырды.", "Сәлемдеме жоғалып кетті.",
             "Курьер келмеді.", "Екі күнде жеткіземіз деп, бір ай өтті.", "Тапсырыс бір айдан бері «жолда» деп тұр.",
             "Тапсырыс әлі күнге дейін келген жоқ."],
}
KK_REQUEST = {
    "refund": ["Ақшамды қайтарыңыз.", "Ақшаны қайтаруды талап етемін.", "Ақшамды қайтаруларыңызды сұраймын."],
    "replacement": ["Ауыстырып беріңіз.", "Дұрыс тауар жіберіңіз.", "Ауыстыруды талап етемін."],
    "delivery": ["Қашан жеткізесіздер?", "Тапсырысым қайда?", "Тезірек жеткізіңіздер!"],
    "compensation": ["Ең болмаса жеңілдік жасаңыз.", "Құнының бір бөлігін өтеңіз.", "Қолайсыздық үшін бонус беріңіздер."],
    "cancel": ["Тапсырысты болдырмаңыз.", "Тапсырыстан бас тартамын.", "Керек емес енді, болдырмаңыз."],
    "apology_explanation": ["Не болып жатқанын түсіндіріңіз.", "Жағдайды шешіңіздер.", "Шара қолданыңыздар.",
                            "Ең болмаса кешірім сұраңыздар."],
}
KK_VENT = ["Енді бұл жерден тапсырыс бермеймін.", "Ешкімге ұсынбаймын.", "Көңілім қатты қалды.", "Сервис өте нашар."]
KK_TITLE = ["Сұмдық", "Жаман сервис", "Ұсынбаймын", "Көңілім қалды", "Өте нашар", "Ұят"]
KK_GREET = ["Сәлеметсіз бе.", "Қайырлы күн."]
KK_SHOP_OPENER = ["{shop} арқылы тапсырыс бердім.", "{shop} қосымшасынан тапсырыс бердім.", "Бірінші рет жазып тұрғаным жоқ."]
KK_EXTRA = {"order_id": "Тапсырыс нөмірі <ORDER_ID>.", "courier": "Курьер <NAME> телефон көтермейді.",
            "box_ok": "Қорап мыжылған, бірақ тауардың өзі бүтін."}

REPLY = {
    "ru": {"greet": ["Здравствуйте!", "Добрый день!"],
           "damaged": ["Нам очень жаль, что товар пришёл повреждённым.", "Приносим извинения за повреждённый товар."],
           "wrong_item": ["Приносим извинения за то, что вы получили не тот товар.", "Нам жаль, что заказ собрали неправильно."],
           "late": ["Приносим извинения за задержку доставки.", "Нам жаль, что заказ задерживается."],
           "refund": "Мы проверим заказ и поможем оформить возврат денег.",
           "replacement": "Мы проверим заказ и поможем с заменой товара.",
           "delivery": "Мы уточним статус доставки и свяжемся с вами.",
           "compensation": "Мы рассмотрим вашу просьбу о компенсации и свяжемся с вами.",
           "cancel": "Мы поможем отменить заказ.",
           "apology_explanation": "Мы разберёмся в ситуации и сообщим вам результат.",
           "unspecified": "Мы передадим ваш отзыв ответственному отделу."},
    "kz": {"greet": ["Сәлеметсіз бе!", "Қайырлы күн!"],
           "damaged": ["Тауардың зақымдалып келгені үшін кешірім сұраймыз."],
           "wrong_item": ["Басқа тауар келгені үшін кешірім сұраймыз.", "Тапсырыстың дұрыс жиналмағаны үшін кешірім сұраймыз."],
           "late": ["Жеткізудің кешіккені үшін кешірім сұраймыз."],
           "refund": "Тапсырысыңызды тексеріп, ақшаны қайтаруға көмектесеміз.",
           "replacement": "Тапсырысыңызды тексеріп, тауарды ауыстыруға көмектесеміз.",
           "delivery": "Жеткізу мәртебесін нақтылап, сізбен хабарласамыз.",
           "compensation": "Өтемақы туралы өтінішіңізді қарап, сізбен хабарласамыз.",
           "cancel": "Тапсырысты болдырмауға көмектесеміз.",
           "apology_explanation": "Жағдайды анықтап, нәтижесін сізге хабарлаймыз.",
           "unspecified": "Пікіріңізді жауапты бөлімге жеткіземіз."},
}

FOLD = str.maketrans("әғқңөұүһіӘҒҚҢӨҰҮҺІ", "агкноуухиАГКНОУУХИ")
LATIN = dict(zip("аәбвгғдеёжзийкқлмнңоөпрстуұүфхһцчшщъыіьэюя",
                 ["a", "a", "b", "v", "g", "g", "d", "e", "e", "zh", "z", "i", "i", "k", "q", "l", "m", "n", "n", "o", "o",
                  "p", "r", "s", "t", "u", "u", "u", "f", "h", "h", "ts", "ch", "sh", "sh", "", "y", "i", "", "e", "iu", "ia"]))
EMOJI = ["😡", "😤", "👎", "🤬", "😢", "😞"]
assert len(LATIN) == 42


def cap(s):
    return s[:1].upper() + s[1:]


def to_latin(text):
    """Kazakh written in Latin letters, as some people type it."""
    out = []
    for ch in text:
        low = ch.lower()
        lat = LATIN.get(low)
        out.append(ch if lat is None else (lat.capitalize() if ch != low else lat))
    return "".join(out)


class Builder:
    def __init__(self, rng, split):
        self.rng, self.split = rng, split

    def pick(self, items):
        """Training never sees the last phrase of a list with 3+ items; validation can."""
        pool = items[:-1] if self.split == "train" and len(items) >= 3 else items
        return self.rng.choice(pool)

    def weighted(self, probs):
        return self.rng.choices(list(probs), weights=list(probs.values()))[0]

    def problem_clause(self, lang, problem, product, speaker):
        if lang == "ru":
            if product == "unknown":
                return self.pick(RU_UNKNOWN[problem]).format(**speaker)
            nom, acc, g = self.pick(RU_NOUNS[product])
            bank = RU_PRODUCT[problem]
            templates = bank.get(product, []) + bank.get("*", [])
            forms = {k: v[g] for k, v in RU_FORMS.items()}
            forms.update({"N": cap(nom), "n": nom, "a": acc, "Arrived": cap(forms["arrived"]), **speaker})
            return self.pick(templates).format(**forms)
        if product == "unknown":
            return self.pick(KK_UNKNOWN[problem])
        noun = self.pick(KK_NOUNS[product])
        bank = KK_PRODUCT[problem]
        templates = bank.get(product, []) + bank.get("*", [])
        return self.pick(templates).format(K=cap(noun), k=noun)

    def request_clause(self, lang, request):
        if request == "unspecified":
            return self.pick(RU_VENT if lang == "ru" else KK_VENT) if self.rng.random() < 0.6 else None
        return self.pick((RU_REQUEST if lang == "ru" else KK_REQUEST)[request])

    def reply(self, lang, problem, request):
        r = REPLY[lang]
        return f"{self.rng.choice(r['greet'])} {self.rng.choice(r[problem])} {r[request]}"

    def example(self):
        rng = self.rng
        lang = self.weighted(LANG_P)
        problem = rng.choice(list(REQUEST_P))
        product = "unknown" if rng.random() < 0.30 else rng.choice(CATEGORIES)
        request = self.weighted(REQUEST_P[problem])
        speaker = rng.choice(RU_SPEAKER)
        shop = rng.choice(SHOPS)

        body = "ru" if lang == "ru" else "kz" if lang == "kz" else rng.choice(["ru", "kz"])
        other = {"ru": "kz", "kz": "ru"}[body]
        parts = []                                    # (language, sentence)
        extra = RU_EXTRA if body == "ru" else KK_EXTRA

        mixed_opener = lang == "mixed" and rng.random() < 0.4
        if mixed_opener:
            bank = RU_SHOP_OPENER[:2] if other == "ru" else KK_SHOP_OPENER[:2]
            parts.append((other, rng.choice(bank).format(shop=shop, **speaker)))
        elif rng.random() < 0.3:
            opener = self.pick((RU_GREET + RU_SHOP_OPENER) if body == "ru" else (KK_GREET + KK_SHOP_OPENER))
            parts.append((body, opener.format(shop=shop, **speaker)))
        if problem != "damaged" and rng.random() < 0.05:
            parts.append((body, extra["box_ok"]))
        parts.append((body, self.problem_clause(body, problem, product, speaker)))
        if request in ("refund", "compensation", "apology_explanation", "unspecified") and rng.random() < 0.08:
            second = rng.choice([p for p in REQUEST_P if p != problem])
            parts.append((body, self.problem_clause(body, second, "unknown", speaker)))
        if problem == "late" and rng.random() < 0.05:
            parts.append((body, extra["courier"]))
        if rng.random() < 0.06:
            parts.append((body, extra["order_id"]))

        req_lang = other if (lang == "mixed" and not mixed_opener) else body
        clause = self.request_clause(req_lang, request)
        if clause is None and lang == "mixed" and not mixed_opener:
            clause = self.pick(RU_VENT if req_lang == "ru" else KK_VENT)
        if clause:
            parts.append((req_lang, clause))
            if request != "unspecified" and rng.random() < 0.08:
                others = [r for r in REQUEST_P[problem] if r not in (request, "unspecified")]
                parts.append((req_lang, self.request_clause(req_lang, rng.choice(others))))

        if lang == "mixed":
            words = Counter()
            for l, s in parts:
                words[l] += len(s.split())
            reply_lang = parts[0][0] if words["ru"] == words["kz"] else max(words, key=words.get)
        else:
            reply_lang = lang
        text = " ".join(s for _, s in parts)

        if rng.random() < 0.35:
            title = self.pick(RU_TITLE if parts[0][0] == "ru" else KK_TITLE)
            text = f"{title}{rng.choice(['.', '!', '!!!'])} {text}"
        if lang in ("kz", "mixed") and rng.random() < 0.25:
            text = text.translate(FOLD)
        if lang == "kz" and rng.random() < 0.04:
            text = to_latin(text)
        if rng.random() < 0.25:
            text = re.sub(r"<(\w+)>", lambda m: f"<{m.group(1).upper()}>", text.lower())   # keep tags like <NAME>

        if rng.random() < 0.06:
            words = text.split()
            long = [i for i, w in enumerate(words) if len(w) >= 6 and w.isalpha()]
            if long:
                i = rng.choice(long)
                j = rng.randrange(1, len(words[i]) - 1)
                words[i] = words[i][:j] + words[i][j + 1:]
                text = " ".join(words)
        if rng.random() < 0.15:
            text = text.rstrip(".!")
        if rng.random() < 0.12:
            text += " " + rng.choice(EMOJI)

        labels = {"product": product, "problem_type": problem, "customer_request": request, "language": lang}
        reply = self.reply(reply_lang, problem, request)
        return {"text": text, **labels, "reply": reply,
                "target": json.dumps(labels, ensure_ascii=False) + "\n" + reply}


def build(split, n, rng, seen):
    b, rows = Builder(rng, split), []
    while len(rows) < n:
        ex = b.example()
        key = re.sub(r"\W+", " ", ex["text"].lower()).strip()
        if key in seen:
            continue
        seen.add(key)
        rows.append({"id": f"syn_{split}_{len(rows) + 1:04d}", **ex, "is_synthetic": 1,
                     "generator": GENERATOR, "split": split})
    return rows


def main():
    rng, seen = random.Random(SEED), set()
    out = Path("data/synthetic")
    out.mkdir(parents=True, exist_ok=True)
    for split, n in (("train", N_TRAIN), ("val", N_VAL)):
        rows = build(split, n, rng, seen)
        with open(out / f"{split}.jsonl", "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(split, len(rows), {k: dict(Counter(r[k] for r in rows)) for k in ("language", "problem_type")})


if __name__ == "__main__":
    main()
