# Plantilles de correu · Intranet BDBR

> **On són:** les plantilles 1 i 5 (Supabase Auth) són en aquesta carpeta. Les 2, 3, 4 i 6 (les que envia el backend amb Jinja2) viuen a `backend/app/emails/templates/`, perquè fan falta dins la imatge del backend.

Totes en català, HTML amb taules i estils en línia (compatibles amb Gmail, Outlook i Apple Mail), amb la mateixa imatge que la intranet.

| Fitxer | Quan s'envia | Assumpte | Motor |
|---|---|---|---|
| 1-invitacio.html | Alta d'un membre nou (invitació) | Et donem la benvinguda a la colla · Intranet BDBR | Supabase Auth (sintaxi `{{ .ConfirmationURL }}`) |
| 2-bolo-nou.html | Es crea un bolo (si l'interruptor està activat) | Nou bolo: {{ titol }} · {{ data }} | Jinja2 (FastAPI + Resend) |
| 3-reunio-nova.html | Es crea una reunió (si l'interruptor està activat) | Nova reunió: {{ titol }} · {{ data }} | Jinja2 (FastAPI + Resend) |
| 4-recordatori-assaig.html | El dia abans d'un assaig al qual estàs apuntat | Demà tens assaig · {{ data }} | Jinja2 (FastAPI + Resend) |
| 5-recuperar-contrasenya.html | Un membre demana recuperar la contrasenya | Restableix la teva contrasenya · Intranet BDBR | Supabase Auth |
| 6-canvi-bolo.html | Es modifica o cancel·la un bolo | Canvi al bolo: {{ titol }} | Jinja2 (FastAPI + Resend) |

## Variables comunes (Jinja2)
`logo_url` (URL pública del logo ocre, p. ex. a R2), `url` (enllaç a la pàgina a la intranet), `prefs_url` (perfil, per desactivar avisos), `nom`.

## Notes
- Els correus 2, 3, 4 i 6 es poden desactivar per usuari (preferències del perfil) i no s'envien als usuaris donats de baixa.
- Els correus 1 i 5 es configuren al panell de Supabase (Authentication > Email Templates: «Invite user» i «Reset password»), enganxant-hi l'HTML i l'assumpte. Allà el logo ha de ser una URL fixa (no `{{ logo_url }}`).
- El logo ha de ser una imatge PNG amb URL pública; molts clients de correu no mostren SVG.

## Plantilles de Supabase (1 i 5)

Com que Supabase no coneix `{{ logo_url }}`, cal generar-ne una còpia amb la URL pública del logo:

```bash
cd backend && .venv/bin/python -m app.scripts.render_auth_templates https://…/logo.png
```

Escriu `emails/dist/*.html` (no es puja al repositori) i mostra l'assumpte de cada una. Enganxa'ls a Supabase → Authentication → Email Templates («Invite user» i «Reset password»).
