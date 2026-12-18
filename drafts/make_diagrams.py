#!/usr/bin/env python3
"""Generate the docs site diagrams with a shared design system.

Run from the docs repo root:  python3 drafts/make_diagrams.py

Design system:
  - Role-coded colors: app (brand purple), data (teal), gw (amber),
    ext (slate, dashed), vendor (indigo), danger (red).
  - Boxes: colored header bar with white title, tinted body, drop shadow.
  - Zones: dashed tinted boundaries with an uppercase label.
  - Arrows: 2px slate with arrowheads; labels sit on a theme-aware halo.
  - Every text is width-asserted against its container: the script fails
    loudly instead of shipping overflowing text.

Output files keep their existing names so no MDX references change.
"""
import os

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "images")

# ---------------------------------------------------------------- design
ROLES = {
    #        header   body     stroke   label   hdr_d    body_d   stroke_d label_d
    "app":    ("#7C3AED", "#F5F1FE", "#D8C8FA", "#6D28D9", "#9F67F0", "#241E38", "#4E3E82", "#C4B5FD"),
    "data":   ("#0F766E", "#EFFAF8", "#BFE5E0", "#0F766E", "#14B8A6", "#12262A", "#2C5D57", "#5EEAD4"),
    "gw":     ("#B45309", "#FEF7EC", "#F3DCB2", "#B45309", "#E08A2E", "#2A2014", "#7A5A22", "#FBBF24"),
    "ext":    ("#64748B", "#F8FAFC", "#DDE3EA", "#475569", "#8B98AB", "#1A2029", "#39424F", "#B3BDCB"),
    "vendor": ("#4F46E5", "#EEF0FE", "#CCD0F8", "#4F46E5", "#7C74F0", "#1D1B33", "#413B85", "#C7CDF9"),
    "danger": ("#DC2626", "#FEF2F2", "#F8C9C9", "#DC2626", "#EF5350", "#2B1516", "#7A2E2E", "#FCA5A5"),
}
HDR = 24          # header bar height
PAGE_BG_L, PAGE_BG_D = "#FFFFFF", "#14111F"

SANS = "ui-sans-serif, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = 'ui-monospace, SFMono-Regular, Menlo, monospace'


def text_w(s, size, ls=0.0, mono=False):
    """Approximate rendered width; conservative on purpose."""
    per = size * (0.62 if not mono else 0.60)
    return len(s) * per + len(s) * ls


def fits(s, max_w, size, ls=0.0, mono=False, ctx=""):
    w = text_w(s, size, ls, mono)
    assert w <= max_w, f"TEXT OVERFLOW ({ctx}): '{s}' ~{w:.0f}px > {max_w}px"
    return True


# ---------------------------------------------------------------- svg builders
class Svg:
    def __init__(self, w, h, aria):
        self.w, self.h, self.aria = w, h, aria
        self.parts = []

    def raw(self, s):
        self.parts.append(s)

    def zone(self, x, y, w, h, label, role="app", ls=2.0):
        r = ROLES[role]
        fits(label, w - 24, 10, ls, ctx=f"zone '{label}'")
        self.raw(f'<rect class="zx-{role}" x="{x}" y="{y}" width="{w}" height="{h}" rx="14" '
                 f'fill="{r[1]}" fill-opacity="0.55" stroke="{r[2]}" stroke-width="1.4" stroke-dasharray="7 4"/>')
        self.raw(f'<text class="zl-{role}" x="{x + w/2}" y="{y + 20}" text-anchor="middle" '
                 f'fill="{r[3]}" font-weight="700" font-size="10" letter-spacing="{ls}" font-family="{SANS}">{label}</text>')

    def box(self, x, y, w, h, role, title, subs=None, title_size=12.5, note=None):
        subs = subs or []
        assert h >= HDR + (len(subs) * 16 + (14 if note else 0)) + 8, f"box too short: {title}"
        fits(title, w - 16, title_size, 0, ctx=f"title '{title}'")
        for s in subs:
            fits(s, w - 12, 10.5, ctx=f"sub '{s}' in '{title}'")
        r = ROLES[role]
        top, bot = _rtop(x, y, w, HDR, 9), _rbot(x, y + HDR, w, h - HDR, 9)
        self.raw(f'<rect x="{x+2.5}" y="{y+3}" width="{w}" height="{h}" rx="9" fill="#1A1523" fill-opacity="0.10"/>')
        self.raw(f'<path class="bh-{role}" fill="{r[0]}" d="{top}"/>')
        self.raw(f'<path class="bx-{role}" fill="{r[1]}" stroke="{r[2]}" stroke-width="1.4" d="{bot}"/>')
        self.raw(f'<text class="bt" x="{x + w/2}" y="{y + HDR/2 + 4.5}" text-anchor="middle" fill="#FFFFFF" '
                 f'font-weight="600" font-size="{title_size}" font-family="{SANS}">{title}</text>')
        ty = y + HDR + 18
        for s in subs:
            self.raw(f'<text class="bs" x="{x + w/2}" y="{ty}" text-anchor="middle" fill="#57506A" '
                     f'font-size="10.5" font-family="{SANS}">{s}</text>')
            ty += 16
        if note:
            self.raw(f'<text class="bn" x="{x + w/2}" y="{y + h - 8}" text-anchor="middle" fill="#8B84A0" '
                     f'font-size="9.5" font-style="italic" font-family="{SANS}">{note}</text>')

    def chip(self, x, y, w, h, text, role="app"):
        fits(text, w - 14, 10.5, mono=True, ctx=f"chip '{text}'")
        r = ROLES[role]
        self.raw(f'<rect class="ch-{role}" x="{x}" y="{y}" width="{w}" height="{h}" rx="7" '
                 f'fill="{r[1]}" stroke="{r[2]}" stroke-width="1.2"/>')
        self.raw(f'<text class="ct" x="{x + w/2}" y="{y + h/2 + 4}" text-anchor="middle" fill="#3D3560" '
                 f'font-size="10.5" font-family="{MONO}">{text}</text>')

    def arrow(self, d, label=None, lx=None, ly=None, danger=False, dashed=False, cls=None):
        if danger:
            stroke, width, marker = "#DC2626", 2.4, "mkd"
        else:
            stroke, width, marker = "#7C8797", 2.0, "mk"
        dash = ' stroke-dasharray="6 4"' if dashed else ""
        k = "ar-dg" if danger else (cls or "ar")
        self.raw(f'<path class="{k}" d="{d}" fill="none" stroke="{stroke}" stroke-width="{width}"{dash} marker-end="url(#{marker})"/>')
        if label:
            w = text_w(label, 10.5) + 12
            if lx is None or ly is None:
                raise ValueError("label needs lx/ly")
            fill = "#DC2626" if danger else "#55607A"
            cls2 = "al-dg" if danger else "al"
            self.raw(f'<rect class="halo" x="{lx - w/2}" y="{ly - 9}" width="{w}" height="15" rx="4" '
                     f'fill="#FFFFFF" fill-opacity="0.9"/>')
            self.raw(f'<text class="{cls2}" x="{lx}" y="{ly + 4}" text-anchor="middle" fill="{fill}" '
                     f'font-size="10.5" font-family="{SANS}">{label}</text>')

    def plain_text(self, x, y, s, size=10.5, anchor="middle", cls="bs", mono=False, color=None):
        w = text_w(s, size, mono=mono)
        if anchor == "middle":
            assert x - w/2 >= 0 and x + w/2 <= self.w, \
                f"TEXT OFF-CANVAS: '{s}' at x={x} ~{w:.0f}px wide (canvas {self.w})"
        fill = color or ("#57506A" if cls == "bs" else "#55607A")
        fam = MONO if mono else SANS
        self.raw(f'<text class="{cls}" x="{x}" y="{y}" text-anchor="{anchor}" fill="{fill}" '
                 f'font-size="{size}" font-family="{fam}">{s}</text>')

    def blocked(self, x1, y1, x2, y2, label, lx, ly):
        self.raw(f'<line class="ar-dg" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#DC2626" stroke-width="2.4"/>')
        self.raw(f'<line class="ar-dg" x1="{x1}" y1="{y2}" x2="{x2}" y2="{y1}" stroke="#DC2626" stroke-width="2.4"/>')
        self.raw(f'<rect class="halo" x="{lx - 42}" y="{ly - 9}" width="84" height="15" rx="4" '
                 f'fill="#FFFFFF" fill-opacity="0.9"/>')
        self.raw(f'<text class="al-dg" x="{lx}" y="{ly + 4}" text-anchor="middle" fill="#DC2626" '
                 f'font-weight="600" font-size="10.5" font-family="{SANS}">{label}</text>')

    def render(self):
        # <style> carries ONLY dark-mode overrides; light mode is fully encoded in
        # presentation attributes so the diagrams render even if CSS is stripped.
        # Mintlify lowercases element tags on deploy, so no camelCase tags are used.
        d = ["<style>", "@media (prefers-color-scheme: dark) {"]
        for name, r in ROLES.items():
            d.append(f".bh-{name} {{ fill: {r[4]}; }} .bx-{name} {{ fill: {r[5]}; stroke: {r[6]}; }}")
            d.append(f".zx-{name} {{ fill: {r[5]}; stroke: {r[6]}; }}")
            d.append(f".zl-{name} {{ fill: {r[7]}; }}")
            d.append(f".ch-{name} {{ fill: {r[5]}; stroke: {r[6]}; }}")
        d.append(f".bs {{ fill: #B0A6CC; }} .bn {{ fill: #8B84A0; }} .ct {{ fill: #C5BCE8; }} .al {{ fill: #A7B2C9; }}")
        d.append(".halo { fill: #14111F; fill-opacity: 0.88; }")
        d.append(".ar { stroke: #7E8899; } .ar-dg { stroke: #EF5350; } .mk { fill: #7E8899; } .mkd { fill: #EF5350; }")
        d.append("}")
        d.append("</style>")
        defs = ('<defs>'
                '<marker id="mk" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" '
                'orient="auto-start-reverse"><path class="mk" fill="#7C8797" d="M 0 1 L 9 5 L 0 9 z"/></marker>'
                '<marker id="mkd" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" '
                'orient="auto-start-reverse"><path class="mkd" fill="#DC2626" d="M 0 1 L 9 5 L 0 9 z"/></marker>'
                '</defs>')
        return (f'<svg width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
                f'xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{self.aria}">\n'
                + "\n".join(d) + "\n" + defs + "\n" + "\n".join(self.parts) + "\n</svg>\n")



def _rtop(x, y, w, h, r):
    return f"M {x},{y+r} Q {x},{y} {x+r},{y} H {x+w-r} Q {x+w},{y} {x+w},{y+r} V {y+h} H {x} Z"


def _rbot(x, y, w, h, r):
    return f"M {x},{y} H {x+w} V {y+h-r} Q {x+w},{y+h} {x+w-r},{y+h} H {x+r} Q {x},{y+h} {x},{y+h-r} Z"


def save(svg, name):
    path = os.path.join(OUT, name)
    with open(path, "w") as f:
        f.write(svg.render())
    print(f"wrote {name} ({svg.w}x{svg.h})")


# ================================================================ diagrams
def architecture():
    s = Svg(1000, 500, "KryptoVault single-tenant architecture: browser and third-party apps reach the instance's frontend and API, which use MongoDB and Redis; workers share the queue; outbound only to your infrastructure and the vendor control plane")
    s.zone(250, 40, 460, 430, "KRYPTOVAULT INSTANCE · SINGLE TENANT")
    s.box(290, 88, 160, 74, "app", "Frontend", ["nginx · React SPA", ":8080"])
    s.box(290, 200, 160, 110, "app", "API", ["Flask · gunicorn", ":8443 · /api/v1", "REST + Agent API"])
    s.box(290, 350, 160, 92, "app", "Workers", ["Huey consumers", "primary + secondary", "scheduled jobs"])
    s.box(530, 88, 140, 74, "data", "MongoDB", ["all durable state", "22 collections"])
    s.box(530, 200, 140, 110, "data", "Redis / Valkey", ["sessions · queue", "locks · cache", "DBs 0-8"])
    s.box(30, 88, 160, 74, "ext", "Browser", ["your users"])
    s.box(30, 350, 180, 92, "ext", "Third-party apps", ["scripts · CI · services", "service-account keys"])
    s.box(770, 88, 190, 84, "vendor", "Control plane", ["vendor-operated", "license · feedback"])
    s.box(770, 350, 190, 92, "ext", "Your infrastructure", ["networks · CAs · DNS", "cloud · via gateways"])
    s.arrow("M 190 125 L 288 125", "HTTPS", 240, 112)
    s.plain_text(240, 145, "TLS at your proxy", 10)
    s.arrow("M 370 162 L 370 198", "REST calls", 380, 184, cls="ar")
    s.arrow("M 190 390 L 288 272", "Agent API", 228, 320)
    s.arrow("M 450 230 L 528 138")
    s.arrow("M 450 252 L 528 252")
    s.arrow("M 450 385 L 528 292")
    s.arrow("M 450 358 L 528 155")
    s.arrow("M 450 214 L 470 214 L 470 74 L 800 74 L 800 86", "outbound · license check · feedback", 620, 68, dashed=True)
    s.arrow("M 710 395 L 768 395", "discovery · signing · deploy", 712, 380, dashed=True)
    save(s, "architecture.svg")


def architecture_simple():
    s = Svg(900, 310, "Simplified KryptoVault architecture: your browser, your dedicated instance containing the application and your data, and your infrastructure")
    s.zone(300, 30, 300, 240, "YOUR DEDICATED INSTANCE")
    s.box(330, 62, 240, 82, "app", "The application", ["web UI · scans · renewals · alerts"])
    s.box(330, 168, 240, 82, "data", "Your data", ["two databases you own", "certificates · secrets"])
    s.box(40, 100, 170, 76, "ext", "Your browser", ["you and your team"])
    s.box(700, 100, 170, 76, "ext", "Your infrastructure", ["networks · CAs · DNS"])
    s.arrow("M 210 138 L 298 138", "HTTPS", 254, 126)
    s.arrow("M 600 138 L 698 138", "only what you allow", 649, 126)
    save(s, "architecture-simple.svg")


def gateway_cloud():
    s = Svg(940, 320, "A cloud-hosted KryptoVault instance scans on-prem networks through a gateway while reaching internet services directly")
    s.zone(20, 40, 260, 240, "CLOUD · YOUR INSTANCE", role="vendor")
    s.box(50, 100, 200, 124, "app", "KryptoVault instance", ["API + workers", "MongoDB + Redis", "one tenant, dedicated"])
    s.box(370, 48, 160, 74, "ext", "Internet", ["CAs · DNS · email"])
    s.box(370, 190, 160, 94, "gw", "Gateway", ["SOCKS5 or HTTP CONNECT", "your existing proxy"])
    s.zone(660, 40, 260, 240, "ON-PREM NETWORK")
    s.box(690, 78, 200, 62, "data", "Web tier", ["scan targets host:port"])
    s.box(690, 160, 200, 62, "app", "App segment", ["internal CAs · SSH targets"])
    s.arrow("M 250 128 L 330 128 L 330 85 L 368 85", "direct HTTPS", 300, 70, dashed=True)
    s.arrow("M 250 230 L 368 232", "scan and push traffic", 309, 220)
    s.arrow("M 530 232 L 658 232", "through the proxy", 594, 220)
    save(s, "gateway-scenario-cloud.svg")


def gateway_deploy():
    s = Svg(940, 300, "A certificate push to an SSH target through a gateway, with pre-commands, backups, file writes, and post-commands")
    s.box(30, 90, 200, 124, "app", "KryptoVault instance", ["certificate is renewed", "private key held in vault"])
    s.box(370, 100, 160, 104, "gw", "Gateway", ["assigned to the", "SSH target"])
    s.box(660, 30, 250, 240, "data", "SSH target", ["lb-01.internal · port 22"])
    s.chip(685, 92, 200, 28, "1. pre-commands", role="gw")
    s.chip(685, 128, 200, 28, "2. backup *.bak-timestamp", role="gw")
    s.chip(685, 164, 200, 28, "3. write cert + key (0600)", role="gw")
    s.chip(685, 200, 200, 28, "4. post-commands", role="gw")
    s.plain_text(785, 252, "per-command outcome logged", 10)
    s.arrow("M 230 150 L 368 150", "SSH/SFTP dialed out", 299, 138)
    s.arrow("M 530 150 L 658 150", "into the segment", 594, 138)
    save(s, "gateway-scenario-deploy.svg")


def gateway_airgap():
    s = Svg(940, 350, "An air-gapped KryptoVault deployment managing internal networks and an internal CA through a gateway, with no route to the internet")
    s.zone(20, 30, 690, 290, "AIR-GAPPED NETWORK · NO INTERNET")
    s.box(50, 80, 200, 114, "app", "KryptoVault instance", ["your MongoDB + Redis", "license checked at boot,", "no call required"])
    s.box(50, 225, 200, 74, "data", "Internal CA", ["HashiCorp Vault PKI"])
    s.box(320, 100, 140, 84, "gw", "Gateway", ["SOCKS proxy", "east-west only"])
    s.box(510, 80, 180, 76, "data", "Restricted segment", ["scans · SSH targets"])
    s.box(510, 185, 180, 76, "app", "Core segment", ["directly routed"])
    s.box(760, 120, 160, 86, "ext", "Internet", ["public CAs · telemetry", "none required"])
    s.arrow("M 250 140 L 318 140")
    s.arrow("M 460 130 L 508 118", "proxied", 484, 100)
    s.arrow("M 250 205 L 480 205 L 480 222 L 508 226", "direct", 380, 196)
    s.arrow("M 150 194 L 150 223")
    s.blocked(716, 158, 752, 190, "no route", 734, 140)
    save(s, "gateway-scenario-airgap.svg")


def egress_fanout():
    s = Svg(900, 330, "The TLS_CA_BUNDLE environment variable fans out to six trust-store variables for requests, OpenSSL, AWS, curl, MongoDB, and Redis")
    s.box(30, 105, 250, 94, "app", "TLS_CA_BUNDLE", ["one PEM file,", "validated at boot"], title_size=12)
    targets = ["REQUESTS_CA_BUNDLE", "SSL_CERT_FILE", "AWS_CA_BUNDLE", "CURL_CA_BUNDLE", "MONGO_TLS_CA_FILE", "REDIS_SSL_CA_FILE"]
    ys = [30, 74, 118, 162, 206, 250]
    for name, y in zip(targets, ys):
        s.chip(560, y, 300, 34, name, role="data")
    s.arrow("M 280 128 L 420 128 L 420 47 L 558 47")
    s.arrow("M 280 138 L 400 138 L 400 91 L 558 91")
    s.arrow("M 280 148 L 380 148 L 380 135 L 558 135")
    s.arrow("M 280 158 L 380 158 L 380 179 L 558 179")
    s.arrow("M 280 168 L 400 168 L 400 223 L 558 223")
    s.arrow("M 280 178 L 420 178 L 420 267 L 558 267")
    s.plain_text(155, 230, "applied with setdefault:", 10.5, cls="al")
    s.plain_text(155, 247, "explicit targets are", 10.5, cls="al")
    s.plain_text(155, 264, "never overwritten", 10.5, cls="al")
    s.plain_text(710, 312, "requests · OpenSSL · AWS SDK · curl · MongoDB · Redis", 10)
    save(s, "egress-tls-fanout.svg")


def deployment_models():
    s = Svg(940, 410, "The two deployment models side by side: a KryptoVault managed service and a self-hosted deployment, both single-tenant")
    s.zone(20, 30, 440, 300, "MANAGED SERVICE", role="vendor")
    s.box(50, 75, 185, 124, "app", "Your instance", ["frontend · API · workers", "GPG-signed images"])
    s.box(255, 75, 180, 124, "data", "MongoDB + Redis", ["dedicated per customer", "region you choose"])
    s.chip(50, 215, 385, 34, "operated by KryptoVault", role="vendor")
    s.plain_text(240, 285, "you provide: domain, DNS records, firewall rules", 10.5)
    s.plain_text(240, 303, "upgrades coordinated with you", 10.5)
    s.zone(480, 30, 440, 300, "SELF-HOSTED")
    s.box(510, 75, 185, 124, "app", "Your instance", ["frontend · API · workers", "same signed images"])
    s.box(715, 75, 180, 124, "ext", "Your environment", ["datacenter · cloud", "or air-gapped"])
    s.chip(510, 215, 385, 34, "operated by you", role="gw")
    s.plain_text(700, 285, "you control: network, TLS edge, upgrade timing", 10.5)
    s.plain_text(700, 303, "vendor access only if you grant it", 10.5)
    r = ROLES["app"]
    s.raw(f'<rect class="zx-app" x="20" y="350" width="900" height="44" rx="10" fill="{r[1]}" fill-opacity="0.55" stroke="{r[2]}" stroke-width="1.4" stroke-dasharray="7 4"/>')
    fits("single-tenant either way · same artifacts · same configuration · same license check", 880, 11.5, ctx="models strip")
    s.raw(f'<text class="zl-app" x="470" y="377" text-anchor="middle" fill="{r[3]}" font-weight="700" font-size="11.5" font-family="{SANS}">single-tenant either way · same artifacts · same configuration · same license check</text>')
    save(s, "deployment-models.svg")


def deployment_single():
    s = Svg(940, 300, "Single-node topology: browser and TLS proxy in front of one Docker host containing the frontend, API, primary worker, and co-located databases")
    s.box(20, 115, 120, 70, "ext", "Browser", ["your users"])
    s.box(180, 115, 130, 70, "gw", "TLS proxy", ["terminates TLS"])
    s.zone(360, 30, 560, 245, "DOCKER HOST · 1 vCPU / 2 GB / 50 GB")
    s.box(390, 72, 160, 62, "app", "Frontend", ["nginx :8080"])
    s.box(590, 72, 160, 62, "app", "API", ["gunicorn :8443"])
    s.box(790, 72, 100, 62, "app", "CLI", ["install"])
    s.box(390, 160, 160, 62, "app", "Worker", ["primary"])
    s.box(590, 160, 300, 62, "data", "MongoDB + Redis", ["co-located · all state"])
    s.arrow("M 140 150 L 178 150")
    s.arrow("M 310 150 L 335 150 L 335 103 L 388 103", "HTTPS", 345, 82)
    s.arrow("M 335 150 L 335 190 L 388 190")
    save(s, "deployment-single-node.svg")


def deployment_standard():
    s = Svg(940, 360, "Standard production topology: a TLS load balancer in front of compute hosts running the API and frontend, a separate worker host, and managed MongoDB and Redis services")
    s.box(20, 60, 110, 70, "ext", "Browser")
    s.box(20, 190, 110, 86, "gw", "TLS LB", ["health:", "/api/ready"])
    s.zone(190, 30, 330, 180, "COMPUTE HOST")
    s.box(215, 72, 130, 64, "app", "API", ["gunicorn :8443"])
    s.box(365, 72, 130, 64, "app", "Frontend", ["nginx :8080"])
    s.box(215, 146, 280, 50, "app", "API replicas", ["optional · same env, stateless"])
    s.zone(190, 230, 330, 110, "WORKER HOST")
    s.box(215, 262, 130, 58, "app", "Primary", ["tasks + schedules"])
    s.box(365, 262, 130, 58, "app", "Secondary", ["tasks · optional"])
    s.zone(570, 30, 350, 310, "MANAGED DATA · PRIVATE NETWORK", role="data")
    s.box(600, 80, 290, 92, "data", "MongoDB", ["managed service · replica-set ready", "2 GB RAM / 34 GiB SSD reference"])
    s.box(600, 200, 290, 92, "data", "Redis / Valkey", ["managed · 1 GB reference", "task queue on DB 3"])
    s.arrow("M 130 95 L 188 95")
    s.arrow("M 75 190 L 75 132")
    s.arrow("M 130 225 L 160 225 L 160 288 L 188 288")
    s.arrow("M 520 100 L 545 100 L 545 126 L 598 126")
    s.arrow("M 520 290 L 545 290 L 545 246 L 598 246")
    s.plain_text(560, 190, "private network", 10.5, cls="al")
    save(s, "deployment-standard.svg")


def deployment_ha():
    s = Svg(940, 380, "High-availability topology: a TLS load balancer over stateless API and frontend replicas, horizontally scaled workers sharing the Redis queue, a MongoDB replica set, and highly available Redis")
    s.box(20, 150, 120, 80, "gw", "TLS LB", ["health check:", "/api/ready"])
    s.zone(200, 30, 360, 170, "STATELESS REPLICAS")
    s.box(225, 72, 150, 58, "app", "API x N", ["any replica serves"])
    s.box(395, 72, 150, 58, "app", "Frontend x N", ["interchangeable"])
    s.box(225, 138, 320, 52, "app", "Shared sessions", ["sessions in Redis · no local state"])
    s.zone(200, 220, 360, 130, "WORKERS · SCALED HORIZONTALLY")
    s.box(225, 262, 150, 58, "app", "Primary", ["schedules"])
    s.box(395, 262, 150, 58, "app", "Secondary x N", ["task throughput"])
    s.zone(620, 30, 300, 320, "HIGHLY AVAILABLE DATA", role="data")
    s.box(645, 80, 250, 110, "data", "MongoDB", ["replica set or Atlas", "automatic failover"])
    s.box(645, 220, 250, 100, "data", "Redis / Valkey", ["replicated or managed", "shared queue on DB 3"])
    s.arrow("M 140 190 L 198 120")
    s.arrow("M 140 200 L 170 200 L 170 290 L 198 290")
    s.arrow("M 560 100 L 590 100 L 590 135 L 643 135")
    s.arrow("M 560 290 L 590 290 L 590 270 L 643 270")
    s.plain_text(600, 195, "one region", 10.5, cls="al")
    save(s, "deployment-ha.svg")


if __name__ == "__main__":
    architecture()
    architecture_simple()
    gateway_cloud()
    gateway_deploy()
    gateway_airgap()
    egress_fanout()
    deployment_models()
    deployment_single()
    deployment_standard()
    deployment_ha()
    print("\nAll diagrams generated; all text fit checks passed.")
