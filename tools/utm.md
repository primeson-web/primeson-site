# UTM-ссылки MOOD

Ссылку ставим целиком. Отчёт в GA4: Отчёты → Источники трафика → Привлечение трафика, там же видно, сколько `generate_lead` дал каждый источник.

## Готовые

**Instagram: шапка профиля**
```
https://primeson-web.github.io/primeson-site/?utm_source=instagram&utm_medium=social&utm_campaign=bio
```

**Instagram: сторис**
```
https://primeson-web.github.io/primeson-site/?utm_source=instagram&utm_medium=social&utm_campaign=stories
```

**Instagram: Direct**
```
https://primeson-web.github.io/primeson-site/?utm_source=instagram&utm_medium=social&utm_campaign=direct
```

**TikTok: профиль**
```
https://primeson-web.github.io/primeson-site/?utm_source=tiktok&utm_medium=social&utm_campaign=bio
```

**Telegram: профиль или канал**
```
https://primeson-web.github.io/primeson-site/?utm_source=telegram&utm_medium=social&utm_campaign=bio
```

**Telegram: личные сообщения клиентам**
```
https://primeson-web.github.io/primeson-site/?utm_source=telegram&utm_medium=social&utm_campaign=direct
```

**Конструктор сайта из сторис**
```
https://primeson-web.github.io/primeson-site/poslugy/rozrobka-saitiv/?utm_source=instagram&utm_medium=social&utm_campaign=stories&utm_content=konstruktor#maker
```

**Визитка или QR-код**
```
https://primeson-web.github.io/primeson-site/?utm_source=qr&utm_medium=offline&utm_campaign=vizytka
```

## Реклама Meta (Instagram и Facebook)

Поле «Параметры URL» в объявлении; значения в скобках Meta подставит сама:
```
utm_source=facebook&utm_medium=paid_social&utm_campaign={{campaign.name}}&utm_content={{ad.name}}&utm_term={{placement}}
```

## Google Ads

UTM не нужны: включить автопометку (gclid) и связать Google Ads с GA4.

## Правила

- Только маленькие латинские буквы, без пробелов: `Instagram` и `instagram` GA4 считает разными источниками.
- `utm_source` — площадка, `utm_medium` — тип (`social`, `paid_social`, `email`, `offline`), `utm_campaign` — место или кампания, `utm_content` — конкретный пост или объявление.
- На ссылки внутри самого сайта UTM не ставить: они перебьют настоящий источник.
- `#раздел` всегда в самом конце, после меток.
- После переезда на домен заменить адрес во всех ссылках.
