"""Official D&D 5e conditions (Polish & English) with rule descriptions and 8-bit sprites."""

from __future__ import annotations

from typing import Any

EXHAUSTION_LEVELS: list[dict[str, Any]] = [
    {"level": 1, "effect": "Utrudnienie w testach cech"},
    {"level": 2, "effect": "Szybkość zmniejszona o połowę"},
    {"level": 3, "effect": "Utrudnienie w rzutach ataku i rzutach obronnych"},
    {"level": 4, "effect": "Maksymalna liczba punktów wytrzymałości zmniejszona o połowę"},
    {"level": 5, "effect": "Szybkość spada do 0"},
    {"level": 6, "effect": "Śmierć"},
]

CONDITIONS: list[dict[str, Any]] = [
    {
        "id": "Nieprzytomny",
        "name_pl": "Nieprzytomny",
        "name_en": "Unconscious",
        "sprite": "cond_nieprzytomny.png",
        "tone": "rose",
        "description": (
            "Postać jest obezwładniona, nie może się ruszać ani mówić i nie jest świadoma otoczenia. "
            "Upuszcza wszystko, co trzyma, i pada na ziemię. Automatycznie przegrywa rzuty obronne "
            "na Siłę i Zręczność. Ataki przeciwko niej mają ułatwienie, a każdy trafiony atak wręcz "
            "(z odległości do 1,5 metra) jest automatycznym trafieniem krytycznym."
        ),
    },
    {
        "id": "Niewidzialny",
        "name_pl": "Niewidzialny",
        "name_en": "Invisible",
        "sprite": "cond_niewidzialny.png",
        "tone": "sky",
        "description": (
            "Istoty nie mogą zobaczyć postaci bez pomocy magii lub specjalnych zmysłów. "
            "Do celów ukrywania się postać jest traktowana jako silnie zasłonięta. "
            "Jej ataki mają ułatwienie, a ataki przeciwko niej mają utrudnienie."
        ),
    },
    {
        "id": "Obezwładniony",
        "name_pl": "Obezwładniony",
        "name_en": "Incapacitated",
        "sprite": "cond_obezwladniony.png",
        "tone": "slate",
        "description": "Postać nie może wykonywać żadnych akcji ani reakcji.",
    },
    {
        "id": "Ogłuszony",
        "name_pl": "Ogłuszony",
        "name_en": "Deafened",
        "sprite": "cond_ogluszony.png",
        "tone": "amber",
        "description": (
            "Postać nic nie słyszy i automatycznie przegrywa wszystkie testy wymagające zmysłu słuchu."
        ),
    },
    {
        "id": "Oszołomiony",
        "name_pl": "Oszołomiony",
        "name_en": "Stunned",
        "sprite": "cond_oszolomiony.png",
        "tone": "amber",
        "description": (
            "Postać jest obezwładniona, nie może się ruszać i mówi z trudem. "
            "Automatycznie przegrywa rzuty obronne na Siłę i Zręczność, a ataki przeciwko niej mają ułatwienie."
        ),
    },
    {
        "id": "Oślepiony",
        "name_pl": "Oślepiony",
        "name_en": "Blinded",
        "sprite": "cond_oslepiony.png",
        "tone": "slate",
        "description": (
            "Postać nic nie widzi i automatycznie przegrywa testy wymagające wzroku. "
            "Jej ataki mają utrudnienie, a ataki wymierzone w nią mają ułatwienie."
        ),
    },
    {
        "id": "Pochwycony",
        "name_pl": "Pochwycony",
        "name_en": "Grappled",
        "sprite": "cond_pochwycony.png",
        "tone": "orange",
        "description": (
            "Szybkość postaci spada do 0 i nie może ona korzystać z żadnych premii do szybkości. "
            "Stan kończy się, gdy pochwytujący zostanie obezwładniony lub gdy efekt odsunie postać poza zasięg."
        ),
    },
    {
        "id": "Powalony",
        "name_pl": "Powalony",
        "name_en": "Prone",
        "sprite": "cond_powalony.png",
        "tone": "orange",
        "description": (
            "Jedyną opcją ruchu postaci jest czołganie się, dopóki nie wstanie (co kosztuje połowę jej szybkości). "
            "Jej ataki mają utrudnienie. Ataki przeciwko niej z odległości do 1,5 metra mają ułatwienie, "
            "natomiast ataki z większej odległości mają utrudnienie."
        ),
    },
    {
        "id": "Przerażony",
        "name_pl": "Przerażony",
        "name_en": "Frightened",
        "sprite": "cond_przerazony.png",
        "tone": "purple",
        "description": (
            "Postać ma utrudnienie w testach cech i rzutach ataku, dopóki źródło jej strachu "
            "znajduje się w polu widzenia. Nie może też dobrowolnie zbliżyć się do źródła strachu."
        ),
    },
    {
        "id": "Skamieniały",
        "name_pl": "Skamieniały",
        "name_en": "Petrified",
        "sprite": "cond_skamienialy.png",
        "tone": "slate",
        "description": (
            "Postać zamienia się w nieożywioną substancję (zwykle kamień), a jej waga rośnie dziesięciokrotnie. "
            "Jest obezwładniona, nieświadoma, nie może się ruszać ani mówić. Ataki przeciwko niej mają ułatwienie, "
            "a ona sama automatycznie przegrywa rzuty obronne na Siłę i Zręczność. Zyskuje odporność na wszystkie "
            "obrażenia oraz niewrażliwość na trucizny i choroby."
        ),
    },
    {
        "id": "Sparaliżowany",
        "name_pl": "Sparaliżowany",
        "name_en": "Paralyzed",
        "sprite": "cond_sparalizowany.png",
        "tone": "amber",
        "description": (
            "Postać jest obezwładniona, nie może się ruszać ani mówić. Automatycznie przegrywa rzuty obronne "
            "na Siłę i Zręczność. Ataki przeciwko niej mają ułatwienie, a trafienia wręcz (z 1,5 metra) "
            "to automatyczne krytyki."
        ),
    },
    {
        "id": "Unieruchomiony",
        "name_pl": "Unieruchomiony",
        "name_en": "Restrained",
        "sprite": "cond_unieruchomiony.png",
        "tone": "orange",
        "description": (
            "Szybkość postaci spada do 0. Ataki przeciwko niej mają ułatwienie, "
            "a jej własne ataki oraz rzuty obronne na Zręczność mają utrudnienie."
        ),
    },
    {
        "id": "Uroczony",
        "name_pl": "Uroczony",
        "name_en": "Charmed",
        "sprite": "cond_uroczony.png",
        "tone": "purple",
        "description": (
            "Postać nie może zaatakować osoby, która ją uroczyła, ani obrać jej za cel szkodliwych zdolności czy zaklęć. "
            "Osoba rzucająca urok ma ułatwienie w testach interakcji społecznych z uroczoną postacią."
        ),
    },
    {
        "id": "Zatruty",
        "name_pl": "Zatruty",
        "name_en": "Poisoned",
        "sprite": "cond_zatruty.png",
        "tone": "emerald",
        "description": "Postać ma utrudnienie w rzutach ataku oraz testach cech.",
    },
    {
        "id": "Koncentracja",
        "name_pl": "Koncentracja",
        "name_en": "Concentration",
        "sprite": "cond_koncentracja.png",
        "tone": "sky",
        "description": (
            "Postać utrzymuje zaklęcie wymagające skupienia. Otrzymanie obrażeń wymusza test podtrzymania "
            "koncentracji (rzut obronny na Kondycję o ST 10 lub połowie otrzymanych obrażeń). "
            "Obezwładnienie lub śmierć natychmiast przerywa koncentrację."
        ),
    },
]

EXHAUSTION_META: dict[str, Any] = {
    "id": "Wyczerpanie",
    "name_pl": "Wyczerpanie",
    "name_en": "Exhaustion",
    "sprite": "cond_wyczerpanie.png",
    "tone": "rose",
    "description": (
        "Specjalny stan mierzony w 6 kumulujących się poziomach. "
        "Każdy kolejny poziom nakłada nową karę (zachowując poprzednie)."
    ),
    "levels": EXHAUSTION_LEVELS,
}

ALLOWED_STATUSES: tuple[str, ...] = tuple(c["id"] for c in CONDITIONS)
