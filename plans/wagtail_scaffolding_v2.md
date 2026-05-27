# Plano: Scaffolding do Wagtail no terralab-ieb

> Gerado em 2026-05-27 · Implementado em 2026-05-27 · Branch: `wag`
>
> Objetivo: preparar o repositório com a infra Wagtail pronta para que cada issue do
> backlog (#4–#28) seja implementada incrementalmente sobre uma base sólida.
> Nenhum issue é implementado aqui — apenas a fundação é criada.

---

## ✅ Status: Implementado

Commit: `e27c634` — `feat: scaffolding Wagtail — home, cms, grupos, wagtail_hooks`

---

## Contexto

O desacoplamento do GeoNode está completo. O repositório é Django 4.2 puro sem dependências
legadas. O backlog de issues inclui demandas que têm fit nativo com Wagtail: página inicial
editável (#28), formulário de comunicação com mídias (#27), histórico de versões (#25),
controle de edição por permissão (#26). Instalar o Wagtail agora como infra disponível
evita reimplementar manualmente esses mecanismos quando cada issue for abordada.

**O que este plano entregou:**
- ✅ Wagtail instalado e integrado ao projeto (sem conflito com o Django existente)
- ✅ `home` app com `HomePage(Page)` — landing page simples e funcional com links para todos
  os templates existentes, editável via Wagtail Admin
- ✅ `cms` app com scaffold de `PecaComunicacao` (modelo pronto, sem views/templates ainda)
- ✅ `AtividadeRegistro` registrado como Snippet (edição de narrativas + base para histórico)
- ✅ `wagtailimages` e `wagtaildocs` configurados (substitutos do PIL manual e FileField)
- ✅ Grupos de usuário criados via management command (base para issue #26)
- ✅ Wagtail Admin em `/cms/`, Django Admin em `/admin/`, app em `/ieb/`

---

## 1. Instalação e Configuração Base ✅

### requirements.txt
```
wagtail>=6.0,<7.0   # adicionado
# modelcluster e taggit entram como dependências automáticas
```

### INSTALLED_APPS (settings.py)
```python
# Wagtail — adicionados antes de 'ieb':
'wagtail.contrib.forms',
'wagtail.contrib.redirects',
'wagtail.embeds',
'wagtail.sites',
'wagtail.users',
'wagtail.snippets',
'wagtail.documents',
'wagtail.images',
'wagtail.search',
'wagtail.admin',
'wagtail',
'modelcluster',
'taggit',
# Novos apps:
'home',   # landing page
'cms',    # conteúdo editorial
```

### Variáveis de configuração (settings.py)
```python
WAGTAIL_SITE_NAME = 'TerraLab IEB'
WAGTAILADMIN_BASE_URL = os.environ.get('WAGTAILADMIN_BASE_URL', 'http://localhost:8000')
LOGIN_REDIRECT_URL = '/'   # após login, vai para a homepage
```

### Middleware adicionado
```python
'wagtail.contrib.redirects.middleware.RedirectMiddleware',
```

### urls.py
```python
from wagtail import urls as wagtail_urls
from wagtail.admin import urls as wagtailadmin_urls
from wagtail.documents import urls as wagtaildocs_urls

urlpatterns = [
    path('admin/',      admin.site.urls),
    path('cms/',        include(wagtailadmin_urls)),    # Wagtail Admin
    path('documents/', include(wagtaildocs_urls)),
    path('accounts/', include('allauth.urls')),
    path('ieb/',       include('ieb.urls')),
    path('',           include(wagtail_urls)),           # HomePage na raiz
]
# Removido: RedirectView de '/' para '/ieb/'
```

---

## 2. App `home` — Landing Page ✅

### Estrutura criada
```
src/home/
├── __init__.py
├── apps.py
├── migrations/__init__.py
├── models.py          ← HomePage + blocks
├── templates/home/
│   └── home_page.html
└── static/home/css/
    └── home.css
```

### Modelo `HomePage`
- `subtitulo` CharField(255)
- `body` StreamField com:
  - `CardSectionBlock` → grade de cards com links para templates do sistema
  - `SecondaryLinkBlock` → links de ferramentas (staff-only opcional)
  - `RichTextBlock` → texto livre editável

Proteção de acesso: `serve()` redireciona para login se não autenticado.
`get_context()` injeta `total_registros` no contexto.

### Layout implementado

```
+------------------------------------------------------------------+
| TerraLab  IEB           Olá, <usuário>  [Admin] [CMS]  [Sair]    |
+------------------------------------------------------------------+
|  <título da página>                                              |
|  <subtítulo>                                                     |
|  <N> registros no sistema                                        |
+------------------------------------------------------------------+
|  O QUE VOCÊ QUER FAZER?                                          |
|  [Card destaque: Registrar]  [Card: Ver Registros]               |
+------------------------------------------------------------------+
|  MONITORAMENTO E RELATÓRIOS                                      |
|  [Metas] [DANIDA] [Apresentação Moore]                           |
+------------------------------------------------------------------+
|  ▼ Links secundários (ex: Form v1, Admin)                        |
+------------------------------------------------------------------+
|  IEB · <ano>                                                     |
+------------------------------------------------------------------+
```

Paleta CSS nativa: `#f0ede8` bg · `#8c4a10` marrom · `#d26b16` laranja.
Grid `repeat(auto-fit, minmax(240px, 1fr))` — responsivo sem framework.

**Conteúdo inicial:** configurar via Wagtail Admin após `migrate`.

---

## 3. App `cms` — Scaffold Editorial ✅

### Estrutura criada
```
src/cms/
├── __init__.py
├── apps.py
├── migrations/__init__.py
└── models.py     ← PecaComunicacao
```

### Modelo `PecaComunicacao`
- `DraftStateMixin` + `RevisionMixin` — draft/publicado + versionamento automático
- `titulo`, `data`, `projeto` (FK nullable → `ieb.Projeto`), `tags`
- `conteudo` StreamField: `texto` (RichText) · `imagem` · `documento` · `video` · `citacao`
- Registrado como `@register_snippet` — aparece em `/cms/snippets/`

Views e templates: a implementar no issue #27.

---

## 4. `AtividadeRegistro` como Snippet ✅

**Arquivo:** `src/ieb/wagtail_hooks.py`

- `AtividadeRegistroViewSet(SnippetViewSet)` com:
  - Campos estruturais `read_only=True`: projeto, componente, atividade, datas, local
  - Campos narrativos editáveis: descricao, desafios, propostas, sucesso, melhores_praticas, comentarios
  - `list_filter = ['projeto']`, `search_fields` nos campos narrativos
- `RevisionMixin`: a adicionar ao model quando o issue #25 for implementado
- Controle de criação (apenas via formulário de campo): a implementar no issue #26

---

## 5. Grupos de Usuário ✅

**Arquivo:** `src/ieb/management/commands/criar_grupos.py`

| Grupo | Escopo futuro |
|---|---|
| `tecnico_campo` | Criar registros, ver seus próprios dados |
| `coordenador` | Editar narrativas, publicar, ver todos os dashboards |
| `financiador_danida` | Read-only: dashboard DANIDA |
| `gestor` | Acesso total |

Permissões por grupo: a configurar no issue #26.

---

## 6. Dockerfile — libvips ✅

`libvips42` e `libvips-dev` adicionados para processamento de imagens Wagtail
(rendições automáticas por tamanho, substitui PIL manual no futuro).

---

## Como ativar o ambiente

```bash
# 1. Rebuild da imagem (libvips + wagtail)
docker compose build

# 2. Subir
docker compose up -d

# 3. Migrate (cria tabelas Wagtail + home + cms)
docker compose exec django python src/manage.py migrate

# 4. Criar grupos base
docker compose exec django python src/manage.py criar_grupos

# 5. Criar superuser (se necessário)
docker compose exec django python src/manage.py createsuperuser

# 6. Configurar homepage no Wagtail Admin
#    Acessar: http://localhost/cms/
#    Settings → Sites → configurar localhost com HomePage como root page
#    Editar a HomePage: adicionar seções de cards com os URL names dos templates
```

---

## Issues endereçados como infraestrutura

| Issue | O que foi preparado |
|---|---|
| #28 Página inicial | `HomePage` no Wagtail Admin, editável sem deploy |
| #27 Formulário de comunicação | `PecaComunicacao` modelo pronto, falta view/template |
| #25 Histórico de versões | `RevisionMixin` pronto em `PecaComunicacao`; a adicionar em `AtividadeRegistro` |
| #26 Controle de edição | Grupos criados; permissões a configurar |

---

## Próximas tarefas

1. **Configurar homepage** via Wagtail Admin com os cards dos templates existentes
2. **Issue #25** — adicionar `RevisionMixin` ao `AtividadeRegistro` (model migration)
3. **Issue #26** — configurar permissões Wagtail por grupo
4. **Issue #27** — criar view e template de listagem/detalhe de `PecaComunicacao`
5. **Issues DASHBOARD** (#14–#19) — django-filter + Chart.js (independente do Wagtail)
