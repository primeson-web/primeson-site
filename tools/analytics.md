# События Google Analytics 4

Код: `assets/analytics.js` (события), `assets/site.js` (подключение после согласия). Стоит на всех страницах.
Локально в Google ничего не уходит: события видно в консоли в `dataLayer`.
Свои визиты: один раз открыть сайт с `?internal=1` на каждом своём устройстве (`?internal=0` снимает метку).

| Событие | Когда | Параметры |
|---|---|---|
| `generate_lead` | переход в Telegram | place, item; из конструктора ещё niche, color, features, promo, price_usd |
| `maker_start` | первый выбор в конструкторе | place |
| `maker_change` | каждый выбор | field, choice, checked, price_usd |
| `maker_copy` | «Скопировать текст» | как у заявки |
| `click_instagram`, `contact_copy` | Instagram, скопирован ник | place |
| `service_open`, `article_open` | открыта услуга или статья из карточки | place, item, link_to |
| `cta_click`, `link_click`, `nav_click` | кнопки, ссылки, меню/подвал/крошки | place, item, link_to |
| `menu_open`, `theme_change`, `cookie_settings_open`, `sound_toggle` | кнопки интерфейса | place или choice |
| `demo_send` | тестовая заявка на главной | place, item |
| `build_step`, `build_skip` | этап сборки сайта, пропуск | choice, step |
| `niche_tab`, `compare_use` | демо по нишам, сравнение | choice; percent |
| `faq_open` | открыт вопрос | place, item |
| `section_view`, `section_time` | блок на экране от 1 с; сколько смотрели | place, seconds |
| `scroll_depth` | 25, 50, 75, 100% | percent |
| `active_time` | 10, 30, 60, 120, 300 активных секунд | seconds |
| `article_read` | статья долистана и 30+ активных секунд | item, seconds |
| `page_exit` | первый уход со страницы или сворачивание | place, percent, seconds |
| `rage_click` | 4+ быстрых клика в одну точку | place, item |
| `text_copy` | скопирован текст (сам текст не пишем) | place |
| `page_not_found` | открыта страница 404 | link_to (битый адрес) |
| `web_vitals`, `js_error` | скорость и ошибки | lcp_ms, cls_x1000; item, link_to |

Со всеми событиями страницы уходит `page_type`: home, services, service, blog, article, contacts, legal, 404.
