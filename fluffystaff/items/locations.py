from dataclasses import dataclass

from fluffystaff.items.moscow_districts import MOSCOW_DISTRICTS


@dataclass(frozen=True)
class City:
    name: str
    districts: dict[str, str]
    area_label: str = "район"
    districts_per_page: int = 12


# Микрорайоны в границах Ангарска по перечню городской Думы.
# https://duma-angarsk.ru/deputati/izber_okrug/
ANGARSK_MICRODISTRICTS = {
    "micro6": "6-й микрорайон",
    "micro6a": "Микрорайон 6А",
    "micro7": "7-й микрорайон",
    "micro7a": "Микрорайон 7А",
    "micro8": "8-й микрорайон",
    "micro9": "9-й микрорайон",
    "micro10": "10-й микрорайон",
    "micro11": "11-й микрорайон",
    "micro12": "12-й микрорайон",
    "micro12a": "Микрорайон 12А",
    "micro13": "13-й микрорайон",
    "micro14": "14-й микрорайон",
    "micro15": "15-й микрорайон",
    "micro17": "17-й микрорайон",
    "micro17a": "Микрорайон 17А",
    "micro18": "18-й микрорайон",
    "micro19": "19-й микрорайон",
    "micro22": "22-й микрорайон",
    "micro29": "29-й микрорайон",
    "micro30": "30-й микрорайон",
    "micro31": "31-й микрорайон",
    "micro32": "32-й микрорайон",
    "micro33": "33-й микрорайон",
    "micro34": "34-й микрорайон",
    "micro35": "35-й микрорайон",
    "micro36": "36-й микрорайон",
    "baykalsk": "Байкальск",
    "european": "Европейский",
    "green_island": "Зелёный остров",
    "kirova": "Кирова",
    "kitoy": "Китой",
    "maysk": "Майск",
    "new_4": "Новый-4",
    "north": "Северный",
    "sunny": "Солнечный",
    "staro_baykalsk": "Старо-Байкальск",
    "staritsa": "Старица",
    "stroitel": "Строитель",
    "cement": "Цементный",
    "shestitysyachnik": "Шеститысячник",
    "south_east": "Юго-Восточный",
}


CITIES = {
    "angarsk": City("Ангарск", ANGARSK_MICRODISTRICTS, area_label="микрорайон"),
    "arkhangelsk": City(
        "Архангельск",
        {
            "varavino": "Варавино-Фактория",
            "isakogorsky": "Исакогорский",
            "lomonosov": "Ломоносовский",
            "may_hill": "Майская Горка",
            "maymaksansky": "Маймаксанский",
            "october": "Октябрьский",
            "north": "Северный",
            "solombalsky": "Соломбальский",
            "tsiglomensky": "Цигломенский",
        },
        area_label="округ",
    ),
    "vladivostok": City(
        "Владивосток",
        {
            "soviet": "Советский",
            "may_day": "Первомайский",
            "lenin": "Ленинский",
            "pervorechensky": "Первореченский",
            "frunze": "Фрунзенский",
        },
    ),
    "voronezh": City(
        "Воронеж",
        {
            "railway": "Железнодорожный",
            "komintern": "Коминтерновский",
            "left_bank": "Левобережный",
            "lenin": "Ленинский",
            "soviet": "Советский",
            "central": "Центральный",
        },
    ),
    "yekaterinburg": City(
        "Екатеринбург",
        {
            "academic": "Академический",
            "verkh_iset": "Верх-Исетский",
            "railway": "Железнодорожный",
            "kirov": "Кировский",
            "lenin": "Ленинский",
            "october": "Октябрьский",
            "ordzhonikidze": "Орджоникидзевский",
            "chkalov": "Чкаловский",
        },
    ),
    "irkutsk": City(
        "Иркутск",
        {
            "lenin": "Ленинский",
            "october": "Октябрьский",
            "right_bank": "Правобережный",
            "sverdlov": "Свердловский",
        },
        area_label="округ",
    ),
    "kazan": City(
        "Казань",
        {
            "aviastroitelny": "Авиастроительный",
            "vakhitov": "Вахитовский",
            "kirov": "Кировский",
            "moscow": "Московский",
            "novo_savinovsky": "Ново-Савиновский",
            "privolzhsky": "Приволжский",
            "soviet": "Советский",
        },
    ),
    "krasnoyarsk": City(
        "Красноярск",
        {
            "railway": "Железнодорожный",
            "kirov": "Кировский",
            "lenin": "Ленинский",
            "october": "Октябрьский",
            "sverdlov": "Свердловский",
            "soviet": "Советский",
            "central": "Центральный",
        },
    ),
    "moscow": City("Москва", MOSCOW_DISTRICTS, districts_per_page=17),
    # Кстовский район входит в городской округ Нижний Новгород.
    # https://admgor.nnov.ru/uploads/magic/ru-RU/Document-0-504-src-1768812703.4073.pdf
    "nizhny_novgorod": City(
        "Нижний Новгород",
        {
            "avtozavod": "Автозаводский",
            "kanavino": "Канавинский",
            "kstovo": "Кстовский",
            "lenin": "Ленинский",
            "moscow": "Московский",
            "nizhny_novgorod": "Нижегородский",
            "prioksky": "Приокский",
            "soviet": "Советский",
            "sormovo": "Сормовский",
        },
    ),
    "novosibirsk": City(
        "Новосибирск",
        {
            "dzerzhinsky": "Дзержинский",
            "railway": "Железнодорожный",
            "zaeltsovsky": "Заельцовский",
            "kalinin": "Калининский",
            "kirov": "Кировский",
            "lenin": "Ленинский",
            "october": "Октябрьский",
            "may_day": "Первомайский",
            "soviet": "Советский",
            "central": "Центральный",
        },
    ),
    "omsk": City(
        "Омск",
        {
            "kirov": "Кировский",
            "lenin": "Ленинский",
            "october": "Октябрьский",
            "soviet": "Советский",
            "central": "Центральный",
        },
        area_label="округ",
    ),
    "orenburg": City(
        "Оренбург",
        {
            "dzerzhinsky": "Дзержинский",
            "lenin": "Ленинский",
            "industrial": "Промышленный",
            "central": "Центральный",
        },
    ),
    "perm": City(
        "Пермь",
        {
            "dzerzhinsky": "Дзержинский",
            "industrial": "Индустриальный",
            "kirov": "Кировский",
            "lenin": "Ленинский",
            "motovilikha": "Мотовилихинский",
            "ordzhonikidze": "Орджоникидзевский",
            "sverdlov": "Свердловский",
        },
    ),
}
