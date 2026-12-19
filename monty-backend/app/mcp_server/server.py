"""The MCP server Claude connects to: read-only tools over the household's money.

Mounted into the FastAPI app (app/main.py). Endpoint: `{PUBLIC_API_URL}/mcp`, Streamable HTTP,
stateless JSON (no long-lived sessions to lose on a restart or to buffer behind a proxy).
"""

from datetime import date, timedelta
from html import escape
from typing import Any
from urllib.parse import urlparse

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions, RevocationOptions
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse, Response

from app.core.config import SessionLocal, settings
from app.finance.models import Category, User
from app.finance.routers.analytics import analytics_overview, analytics_trends
from app.finance.services.budget_limits import limits_as_of
from app.finance.services.daily_budget import compute_day_budget
from app.finance.services.expense_parser import local_today
from app.finance.services.export_service import export_rows
from app.finance.services.salary_schedule import load_schedule
from app.mcp_server.oauth import LoginError, MontyOAuthProvider, complete_login, read_login_request

BASE_URL = settings.PUBLIC_API_URL.rstrip("/")
MAX_ROWS = 2000

INSTRUCTIONS = """\
Монти — семейный бюджет пары в Казахстане. Все суммы в тенге (KZT), целые числа. Время и даты —
по Алматы (UTC+5).

Бюджет считается по зарплатным периодам: от дня зарплаты до дня перед следующей зарплатой, а не по
календарным месяцам. Группы категорий:
- BASE — обязательные траты (продукты, аренда, транспорт);
- COMFORT — желательные траты (кафе, развлечения);
- SAVINGS — переводы в накопления: это не трата, их не надо складывать с расходами;
- INCOME — доходы.
План периода = сумма лимитов BASE + COMFORT. Траты = все BASE + COMFORT, включая категории без
лимита. Норма сбережений = (доход − расходы) / доход.

У каждой операции есть автор (`who`): кто из пары её записал. Доступ только на чтение."""

mcp = FastMCP(
    "Монти",
    instructions=INSTRUCTIONS,
    auth_server_provider=MontyOAuthProvider(),
    auth=AuthSettings(
        issuer_url=BASE_URL,
        resource_server_url=f"{BASE_URL}/mcp",
        client_registration_options=ClientRegistrationOptions(enabled=True),
        revocation_options=RevocationOptions(enabled=True),
        # One authorization server, one resource: there is no other audience a token could be for.
        validate_token_resource=False,
    ),
    stateless_http=True,
    json_response=True,
    # The SDK guards localhost servers against DNS rebinding; this one is public and bearer-authenticated.
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
)


def _caller(db) -> User:
    token = get_access_token()
    user = db.get(User, int(token.subject)) if token and token.subject else None
    if user is None or not user.is_active:
        raise PermissionError("Not authorized")
    return user


def _period_back(periods_back: int) -> tuple[date, date]:
    with SessionLocal() as db:
        schedule = load_schedule(db)
    start, end = schedule.period(local_today())
    for _ in range(periods_back):
        start, end = schedule.period(start - timedelta(days=1))
    return start, end


@mcp.tool()
def list_categories() -> list[dict[str, Any]]:
    """Категории с группой, типом и текущим лимитом на период (null — без лимита)."""
    with SessionLocal() as db:
        _caller(db)
        limits = limits_as_of(db, local_today())
        return [
            {"name": c.name, "icon": c.icon, "group": c.group.value, "type": c.type.value,
             "limit_per_period": limits.get(c.id) or None}
            for c in db.query(Category).order_by(Category.group, Category.name).all()
        ]


@mcp.tool()
def get_transactions(
    start_date: date | None = None,
    end_date: date | None = None,
    category: str | None = None,
    who: str | None = None,
    limit: int = 500,
) -> dict[str, Any]:
    """Операции, новые сверху. Даты — дни по Алматы, обе включительно; без дат — вся история.

    category — название категории (без учёта регистра), who — имя автора. limit до 2000;
    если `truncated` = true, сузьте период.
    """
    limit = max(1, min(limit, MAX_ROWS))
    with SessionLocal() as db:
        _caller(db)
        category_ids = user_ids = None
        if category:
            category_ids = [c.id for c in db.query(Category).all() if c.name.casefold() == category.casefold()]
        if who:
            user_ids = [u.id for u in db.query(User).all() if (u.first_name or "").casefold() == who.casefold()]
        rows = export_rows(db, start_date, end_date, category_ids=category_ids, user_ids=user_ids, limit=limit + 1)
    return {
        "transactions": [
            {"time": r.local_time.isoformat(timespec="minutes"), "category": r.category, "group": r.group,
             "type": r.type, "amount": r.amount, "who": r.who, "comment": r.comment}
            for r in rows[:limit]
        ],
        "truncated": len(rows) > limit,
    }


@mcp.tool()
def get_period_summary(periods_back: int = 0) -> dict[str, Any]:
    """Итоги зарплатного периода: 0 — текущий, 1 — прошлый и т.д.

    Доход, расходы, сбережения, план и прогноз, категории с лимитами, крупные траты, кто сколько
    потратил, сравнение с прошлым периодом (для текущего — на тот же день периода).
    """
    start, end = _period_back(max(0, periods_back))
    with SessionLocal() as db:
        user = _caller(db)
        overview = analytics_overview(start_date=start.isoformat(), end_date=end.isoformat(), current_user=user, db=db)
    overview.pop("cumulative", None)  # a per-day series for the chart: noise in a conversation
    return overview


@mcp.tool()
def get_period_trends(periods: int = 6) -> list[dict[str, Any]]:
    """Доход, расходы и сбережения по последним N зарплатным периодам (2–12), старые сверху."""
    with SessionLocal() as db:
        user = _caller(db)
        return analytics_trends(periods=max(2, min(periods, 12)), current_user=user, db=db)


@mcp.tool()
def get_today_budget() -> dict[str, Any]:
    """Сколько можно тратить сегодня: остаток плана, дней до зарплаты, лимит на день, потрачено сегодня."""
    with SessionLocal() as db:
        _caller(db)
        b = compute_day_budget(db)
    return {
        "period_start": b.period_start.isoformat(), "period_end": b.period_end.isoformat(),
        "plan": b.limit, "spent": b.spent, "remaining": b.remaining, "days_left": b.days_left,
        "daily_limit": b.daily_limit, "spent_today": b.spent_today, "left_today": b.left_today,
        "saved_this_period": b.savings,
    }


# --- login page: the person types the code from the Mini App ---------------------------------

def _login_page(request_token: str, client: str, target: str, error: str | None = None) -> HTMLResponse:
    error_html = f'<p class="error">{escape(error)}</p>' if error else ""
    html = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Монти · подключение Claude</title>
<style>
body{{font-family:-apple-system,system-ui,sans-serif;background:#f6f3ee;color:#1f1d1a;margin:0;display:flex;
min-height:100vh;align-items:center;justify-content:center}}
main{{box-sizing:border-box;background:#fff;border-radius:20px;padding:28px 24px;max-width:360px;width:calc(100% - 32px);
box-shadow:0 2px 20px rgba(0,0,0,.06)}}
h1{{font-size:22px;margin:0 0 8px}} p{{line-height:1.45;margin:0 0 16px;color:#57534e}}
.who{{font-size:14px;background:#f6f3ee;border-radius:12px;padding:10px 12px}}
input{{width:100%;box-sizing:border-box;font-size:24px;letter-spacing:4px;text-align:center;padding:14px;
border:1px solid #d6d3d1;border-radius:14px;text-transform:uppercase;margin-bottom:12px}}
button{{width:100%;font-size:17px;font-weight:600;padding:14px;border:0;border-radius:14px;background:#1f1d1a;color:#fff}}
.error{{color:#b42318}}
</style></head><body><main>
<h1>Подключить Claude к Монти</h1>
<p>Откройте Монти → Настройки → Claude, нажмите «Получить код» и введите его здесь.</p>
<p class="who">Доступ только на чтение получит <b>{escape(client)}</b><br>и вернёт вас на <b>{escape(target)}</b></p>
{error_html}
<form method="post">
<input type="hidden" name="request" value="{escape(request_token)}">
<input name="code" placeholder="XXXX-XXXX" autocomplete="one-time-code" autocapitalize="characters" required autofocus>
<button type="submit">Подключить</button>
</form></main></body></html>"""
    return HTMLResponse(html, status_code=400 if error else 200,
                        headers={"Cache-Control": "no-store", "X-Frame-Options": "DENY"})


@mcp.custom_route("/mcp/login", methods=["GET", "POST"])
async def login(request: Request) -> Response:
    if request.method == "GET":
        token = request.query_params.get("request", "")
    else:
        form = await request.form()
        token = str(form.get("request", ""))
    try:
        parked = read_login_request(token)
    except LoginError as exc:
        return HTMLResponse(f"<p>{escape(str(exc))}</p>", status_code=400)
    client = parked.get("client_name") or "Claude"
    target = urlparse(parked["redirect_uri"]).hostname or ""
    if request.method == "GET":
        return _login_page(token, client, target)
    with SessionLocal() as db:
        try:
            redirect = complete_login(db, parked, str(form.get("code", "")))
        except LoginError as exc:
            return _login_page(token, client, target, str(exc))
    return RedirectResponse(redirect, status_code=302)
