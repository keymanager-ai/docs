# KryptoVault Documentation

This repo powers [docs.kryptovault.ai](https://docs.kryptovault.ai/) and is built with
[Mintlify](https://mintlify.com). This file is a contributor guide; Mintlify ignores it
when building the site.

- **Branch for active doc work:** `dev` (merged to `main` for release)
- **Nav / tabs / groups:** defined in `docs.json`
- **Pages:** MDX files, one folder per top-level group

## Working on the docs

```bash
# Preview locally (from this repo root, requires Node):
npx -y mint@latest dev

# Validate navigation, links, frontmatter, and component balance:
python3 drafts/check-links.py
```

Mintlify automatically ignores: `.git`, `.claude`, `node_modules`, `README.md`,
`LICENSE.md`, `CHANGELOG.md`, plus anything in `drafts/` and `*.draft.mdx`.

## Writing style

### Voice and audience

- Audience: **technical operators and integrators**: platform engineers, SREs, security
  teams, and the developers who build against the Agent API. Not executives.
- Precise, direct, active voice, present tense. "KryptoVault discovers certificates…"
- No marketing language ("blazing fast", "world-class"). The product earns trust by being
  specific.
- US English spelling (finalize, organization).
- Every page must be **grounded in the product**. If a capability is planned but not
  shipped, mark it clearly with a `<Note>` saying it's on the roadmap. Never describe
  roadmap features in present tense.

### Sounds human

The docs should read like an experienced engineer wrote them, not a language model.
Watch for these tells when writing or editing:

- **No em-dashes (`—`)** anywhere in prose, tables, titles, or descriptions. Restructure
  the sentence instead: colon, parentheses, comma, or two sentences. En-dashes for
  numeric ranges (`0–8`, `A–Z`) are fine.
- **No AI-vocabulary**: comprehensive, seamless, robust (as praise), leverage, utilize,
  streamline, delve, crucial, pivotal, "It's important to note", "In summary",
  "not just X but Y", unlock/harness/empower/elevate.
- **Vary sentence rhythm.** Not every paragraph needs the same shape, and not every list
  needs three perfectly parallel items. If three adjectives say the same thing, keep one.
- **Some contractions are fine** ("doesn't", "you'll") where a colleague would use them
  in a readme. Don't alternate erratically within a page.
- **Let occasional specifics carry the writing** ("every 45 minutes", "capped at 100")
  rather than stacked adjectives.

### Frontmatter

Every page starts with `title` and `description`. The description is one specific sentence
(used in search results and social cards):

```mdx
---
title: "Certificate discovery"
description: "Scan networks, gateways, and cloud connectors to build a complete certificate inventory."
---
```

### Page structure

1. **Opening** (1–2 short paragraphs): what the feature does and why you'd use it. No
   heading above it; Mintlify renders the page title.
2. **Body**: `##` sections in task order, `###` only when a section needs subsections.
3. **Cross-links**: link to related pages inline (`[vaults](/secrets/vaults)`), relative
   to site root, with `.mdx` omitted.

### Mintlify components

Use the built-in components rather than ad-hoc HTML:

| Component | Use |
|---|---|
| `<CardGroup>` / `<Card>` | Related concepts, entry points to sub-topics |
| `<Steps>` / `<Step>` | Sequential procedures (setup, flows) |
| `<Note>` / `<Warning>` / `<Info>` / `<Tip>` | Callouts, sparingly, one idea each |
| `<Tabs>` / `<Tab>` | Alternative instructions (e.g. per CA type) |
| `<CodeGroup>` | Multiple language variants of one example |
| `<Table>` or MD tables | Enumerations: supported providers, config keys, status values |
| `<ParamField>` / `<ResponseField>` | API reference pages only |

### Terminology (keep consistent)

| Term | Meaning |
|---|---|
| **instance** | A single-tenant KryptoVault deployment. Never say "tenant", "org account", or "your workspace" |
| **gateway** | The connector that links an instance to on-prem networks, CAs, and infrastructure |
| **agent API** | The API surface for third-party integrations and non-human clients |
| **service account** | A machine identity that authenticates to the agent API |
| **vault** | A container for secrets with its own protection key and access rules (not "key vault" in prose; "Key Vault" only as the module name) |
| **protection key** | The key that encrypts a vault's secrets |
| **issuer** | A private Root/Intermediate CA registered directly in KryptoVault |
| **Remote CA** | A connection to an external CA (ZeroSSL ACME, Let's Encrypt, HashiCorp Vault PKI) |
| **Remote DNS** | A connection to an external DNS provider used for ACME DNS challenges |
| **CSR** | Certificate Signing Request |

### Framing rules (product positioning)

- KryptoVault is **single-tenant**: each customer runs a dedicated instance, either
  KryptoVault-managed on dedicated infrastructure, or self-hosted. **Never call the
  product "SaaS"** or imply shared infrastructure.
- Write "your KryptoVault instance" / "the instance", not "our platform".
- Secrets stay with the customer: data residency is a first-class topic, not a footnote.

### Code samples

- Always specify the language on fenced code blocks.
- Shell examples use `curl` and are copy-pasteable against `https://your-instance` style
  hosts. Never embed real credentials or real instance URLs; use placeholders like
  `YOUR_AGENT_API_KEY`.
- JSON bodies and responses must match the real API exactly.

### What "done" looks like for a page

- A reader can complete the task or explain the concept without opening the app.
- Every claim is verifiable against the backend (`KM-Git/backend-customer-app-python`).
- Tables for options, steps for procedures, links to neighbors, no orphan pages.
- 300–1,500 words of body. Thin pages are a bug; walls of text are too.
