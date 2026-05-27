# Plano: Scaffolding do Wagtail no terralab-ieb

> Gerado em 2026-05-27. Objetivo: preparar o repositório com a infra Wagtail pronta para
> que cada issue do backlog (#4–#28) seja implementada incrementalmente sobre uma base sólida.
> Nenhum issue é implementado aqui — apenas a fundação é criada.

---

## Contexto

O desacoplamento do GeoNode está completo. O repositório é Django 4.2 puro sem dependências
legadas. O backlog de issues inclui demandas que têm fit nativo com Wagtail: página inicial
editável (#28), formulário de comunicação com mídias (#27), histórico de versões (#25),
controle de edição por permissão (#26). Instalar o Wagtail agora como infra disponível
evita reimplementar manualmente esses mecanismos quando cada issue for abordada.

**O que este plano entrega:**
- Wagtail instalado e integrado ao projeto (sem conflito com o Django existente)
- `home` app com `HomePage(Page)` — landing page simples e funcional com links para todos
  os templates existentes, editável via Wagtail Admin
- `cms` app com scaffold de `PecaComunicacao` (modelo pronto, sem views/templates ainda)
- `AtividadeRegistro` registrado como Snippet (edição de narrativas + base para histórico)
- `wagtailimages` e `wagtaildocs` configurados (substitutos do PIL manual e FileField)
- Grupos de usuário criados (sem permissões granulares ainda — base para issue #26)
- Wagtail Admin em `/cms/`, Django Admin em `/admin/`, app em `/ieb/`

---

## 1. Instalação e Configuração Base

### requirements.txt
```
wagtail>=6.0,<7.0   # adicionar
# modelcluster e taggit são dependências do wagtail, entram automaticamente
```

### INSTALLED_APPS (settings.py) — adições na ordem correta
```python
# Antes de 'ieb':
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
'home',   # novo app — landing page
'cms',    # novo app — conteúdo editorial
```

### Variáveis de configuração (settings.py)
```python
WAGTAIL_SITE_NAME = 'TerraLab IEB'
WAGTAILADMIN_BASE_URL = 'http://localhost:8000'   # ajustar em produção
LOGIN_REDIRECT_URL = '/'   # após login, ir para homepage (antes: /ieb/)
```

### urls.py (ieb_project)
```python
from wagtail import urls as wagtail_urls
from wagtail.admin import urls as wagtailadmin_urls
from wagtail.documents import urls as wagtaildocs_urls

urlpatterns = [
    path('admin/',      admin.site.urls),
    path('cms/',        include(wagtailadmin_urls)),     # Wagtail Admin
    path('documents/', include(wagtaildocs_urls)),       # downloads de documentos Wagtail
    path('accounts/', include('allauth.urls')),
    path('ieb/',       include('ieb.urls')),
    path('',           include(wagtail_urls)),           # HomePage Wagtail na raiz
]
# Remover: RedirectView de '/' para '/ieb/'
```

---

## 2. App `home` — Landing Page

### Estrutura
```
src/home/
├── __init__.py
├── apps.py
├── migrations/
│   └── 0001_initial.py
├── models.py          ← HomePage com StreamField
├── templates/home/
│   └── home_page.html ← template da página
└── static/home/
    └── home.css       ← estilo usando paleta IEB existente
```

### Modelo `HomePage`
```python
# home/models.py
from wagtail.models import Page
from wagtail.fields import StreamField
from wagtail import blocks
from wagtail.admin.panels import FieldPanel
from wagtail.images.blocks import ImageChooserBlock

class ActionCardBlock(blocks.StructBlock):
    titulo      = blocks.CharBlock(label='Título')
    descricao   = blocks.TextBlock(label='Descrição', required=False)
    url_name    = blocks.CharBlock(label='URL Django (ex: atividade_registro_v2)')
    texto_botao = blocks.CharBlock(label='Texto do botão', default='Acessar')
    destaque    = blocks.BooleanBlock(label='Card em destaque', required=False)
    class Meta:
        icon = 'link'
        label = 'Card de Acesso'

class CardSectionBlock(blocks.StructBlock):
    titulo_secao = blocks.CharBlock(label='Título da seção', required=False)
    cards        = blocks.ListBlock(ActionCardBlock())
    class Meta:
        icon = 'grip'
        label = 'Seção de Cards'

class SecondaryLinkBlock(blocks.StructBlock):
    label       = blocks.CharBlock()
    url_name    = blocks.CharBlock()
    apenas_staff = blocks.BooleanBlock(label='Apenas staff', required=False, default=False)
    class Meta:
        icon = 'link'
        label = 'Link Secundário'

class HomePage(Page):
    subtitulo = models.CharField(max_length=255, blank=True)
    body = StreamField([
        ('secao_cards',     CardSectionBlock()),
        ('link_secundario', SecondaryLinkBlock()),
        ('texto_livre',     blocks.RichTextBlock(features=['h2', 'bold', 'italic', 'link'])),
    ], use_json_field=True, blank=True)

    content_panels = Page.content_panels + [
        FieldPanel('subtitulo'),
        FieldPanel('body'),
    ]

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        from ieb.models import AtividadeRegistro
        context['total_registros'] = AtividadeRegistro.objects.count()
        return context

    class Meta:
        verbose_name = 'Página Inicial'
```

### Layout da landing page (mockup)

```
+------------------------------------------------------------------+
| [TerraLab IEB]                       Olá, Eduardo  [Sair]        |
+------------------------------------------------------------------+
|                                                                  |
|  Sistema de Monitoramento de Atividades                          |
|  Instituto Internacional de Educação do Brasil                   |
|  27 de maio de 2026  ·  142 registros no sistema                 |
|                                                                  |
+------------------------------------------------------------------+
|  O QUE VOCÊ QUER FAZER?                                          |
|                                                                  |
|  +-----------------------------+  +---------------------------+  |
|  |  ✏  Registrar Atividade    |  |  📋  Ver Registros        |  |
|  |                             |  |                           |  |
|  |  Preencha o formulário de   |  |  Consulte e filtre todos  |  |
|  |  uma nova atividade com     |  |  os registros de          |  |
|  |  comunidades                |  |  atividades               |  |
|  |                             |  |                           |  |
|  |  [ Abrir Formulário ]       |  |  [ Ver Registros ]        |  |
|  +-----------------------------+  +---------------------------+  |
|                                                                  |
+------------------------------------------------------------------+
|  MONITORAMENTO E RELATÓRIOS                                      |
|                                                                  |
|  +------------------+  +------------------+  +---------------+  |
|  | 📊 Metas         |  | 📈 DANIDA        |  | 🗺 Apres. Moore|  |
|  |                  |  |                  |  |               |  |
|  | Metas vs.        |  | Painel DANIDA    |  | Relatório     |  |
|  | realizado por    |  |                  |  | Moore         |  |
|  | indicador        |  |                  |  |               |  |
|  | [Acessar]        |  | [Acessar]        |  | [Acessar]     |  |
|  +------------------+  +------------------+  +---------------+  |
|                                                                  |
+------------------------------------------------------------------+
|  ▼ FERRAMENTAS ADICIONAIS                                        |
|   Formulário v1 (versão legada)                  [Abrir]         |
|   Admin do sistema (apenas gestores)             [Admin]         |
+------------------------------------------------------------------+
|  IEB · 2026                                                      |
+------------------------------------------------------------------+
```

**Paleta e estilo:** reusar variáveis CSS dos templates existentes
(`#f0ede8` background, `#8c4a10` marrom IEB, `#d26b16` laranja destaque).
Grid CSS nativo: `repeat(auto-fit, minmax(280px, 1fr))` — responsivo sem Bootstrap.

### Conteúdo inicial (dados de seed)

Após `migrate`, criar via `wagtail shell` ou fixture:
- Site root → `HomePage` com título "TerraLab IEB"
- Seção 1: cards "Registrar Atividade" + "Ver Registros"
- Seção 2: cards DANIDA, Metas, Apresentação Moore
- Links secundários: formulário v1, `/admin/` (staff only)

---

## 3. App `cms` — Scaffold Editorial

### Estrutura
```
src/cms/
├── __init__.py
├── apps.py
├── migrations/
├── models.py     ← PecaComunicacao (scaffold — sem views ainda)
└── wagtail_hooks.py
```

### Modelo `PecaComunicacao` (scaffold)
```python
# cms/models.py
from django.db import models
from wagtail.models import DraftStateMixin, RevisionMixin
from wagtail.fields import StreamField
from wagtail import blocks
from wagtail.images.blocks import ImageChooserBlock
from wagtail.documents.blocks import DocumentChooserBlock
from wagtail.snippets.models import register_snippet
from wagtail.admin.panels import FieldPanel, MultiFieldPanel
from modelcluster.fields import ParentalKey
from taggit.managers import TaggableManager

@register_snippet
class PecaComunicacao(DraftStateMixin, RevisionMixin, models.Model):
    titulo  = models.CharField(max_length=255)
    data    = models.DateField()
    projeto = models.ForeignKey(
        'ieb.Projeto', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='pecas_comunicacao'
    )
    conteudo = StreamField([
        ('texto',     blocks.RichTextBlock(label='Texto rico')),
        ('imagem',    ImageChooserBlock(label='Imagem')),
        ('documento', DocumentChooserBlock(label='Documento')),
        ('video',     blocks.EmbedBlock(label='Vídeo (URL)')),
    ], use_json_field=True, blank=True)
    tags = TaggableManager(blank=True)

    panels = [
        MultiFieldPanel([
            FieldPanel('titulo'),
            FieldPanel('data'),
            FieldPanel('projeto'),
            FieldPanel('tags'),
        ], heading='Identificação'),
        FieldPanel('conteudo'),
    ]

    def __str__(self):
        return self.titulo

    class Meta:
        verbose_name = 'Peça de Comunicação'
        verbose_name_plural = 'Peças de Comunicação'
        ordering = ['-data']
```

*Views e templates serão adicionados quando o issue #27 for implementado.*

---

## 4. `AtividadeRegistro` como Snippet (scaffold)

Registrar o modelo existente como Snippet Wagtail sem alterar campos — apenas adiciona
a interface de edição narrativa ao Wagtail Admin e habilita a base para RevisionMixin.

```python
# ieb/wagtail_hooks.py  (novo arquivo)
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet
from wagtail.admin.panels import FieldPanel, MultiFieldPanel, ReadOnlyPanel
from .models import AtividadeRegistro

class AtividadeRegistroSnippetViewSet(SnippetViewSet):
    model = AtividadeRegistro
    add_to_admin_menu = True
    icon = 'doc-full'
    list_display = ['__str__', 'data_inicio', 'projeto']
    # Criação desabilitada: o formulário de campo é o ponto de entrada
    add_view_class = None   # desabilita criar via Wagtail Admin

    panels = [
        ReadOnlyPanel('projeto'),
        ReadOnlyPanel('atividade'),
        ReadOnlyPanel('data_inicio'),
        ReadOnlyPanel('data_final'),
        MultiFieldPanel([
            FieldPanel('descricao'),
            FieldPanel('desafios'),
            FieldPanel('propostas'),
            FieldPanel('sucesso'),
            FieldPanel('melhores_praticas'),
            FieldPanel('comentarios'),
        ], heading='Narrativa (editável)'),
    ]

register_snippet(AtividadeRegistroSnippetViewSet)
```

*RevisionMixin será adicionado ao model quando o issue #25 for implementado.*

---

## 5. Grupos de Usuário (infraestrutura)

Criar os grupos via data migration ou management command (não via admin manual):

| Grupo | Escopo futuro |
|---|---|
| `tecnico_campo` | Criar registros, ver seus próprios dados |
| `coordenador` | Editar narrativas, publicar, ver todos os dashboards |
| `financiador_danida` | Read-only: dashboard DANIDA |
| `gestor` | Acesso total |

```python
# management command: src/ieb/management/commands/criar_grupos.py
from django.contrib.auth.models import Group
Group.objects.get_or_create(name='tecnico_campo')
Group.objects.get_or_create(name='coordenador')
Group.objects.get_or_create(name='financiador_danida')
Group.objects.get_or_create(name='gestor')
```

*Permissões específicas por grupo serão configuradas quando o issue #26 for implementado.*

---

## 6. `wagtailimages` e `wagtaildocs` — Configuração

Nenhuma mudança em modelos agora — apenas tornar disponíveis no Wagtail Admin.

Configurações adicionais no `settings.py`:
```python
WAGTAILIMAGES_IMAGE_MODEL = 'wagtailimages.Image'   # padrão — explicitado para clareza
WAGTAILDOCS_DOCUMENT_MODEL = 'wagtaildocs.Document' # idem

# Pasta de upload (usar os volumes Docker existentes)
MEDIA_ROOT = '/app/media'   # confirmar com Dockerfile
```

*A migração de `AtividadeRegistroFoto.foto` para `wagtailimages.Image` será feita quando
o issue de galeria for implementado.*

---

## Arquivos Críticos

| Arquivo | Mudança |
|---|---|
| `requirements.txt` | + `wagtail>=6.0,<7.0` |
| `src/ieb_project/settings.py` | + INSTALLED_APPS, WAGTAIL_*, LOGIN_REDIRECT_URL |
| `src/ieb_project/urls.py` | + rotas Wagtail; remover RedirectView |
| novo `src/home/` | app com HomePage, template, CSS |
| novo `src/cms/` | app com PecaComunicacao scaffold |
| novo `src/ieb/wagtail_hooks.py` | AtividadeRegistro como Snippet |
| novo `src/ieb/management/commands/criar_grupos.py` | criação dos 4 grupos |
| `Dockerfile` | verificar se `libgdal` e `libvips` estão disponíveis (Wagtail images) |

---

## Verificação

1. `docker compose build && docker compose up`
2. `python manage.py migrate` — cria tabelas Wagtail + home + cms
3. `python manage.py criar_grupos` — cria os 4 grupos
4. `python manage.py createsuperuser` (se necessário)
5. Acessar `/cms/` — Wagtail Admin carrega sem erros
6. Em `/cms/`, criar Site com `HomePage` como root; adicionar conteúdo inicial via StreamField
7. Acessar `/` — landing page renderiza com links para templates existentes
8. Acessar `/ieb/atividade_registro/v2/` — formulário de campo continua funcionando
9. Em `/cms/snippets/`, verificar `PecaComunicacao` listado (sem registros ainda)
10. Em `/cms/snippets/`, verificar `AtividadeRegistro` listado com edição de narrativa disponível
11. `python manage.py test ieb` — zero regressões nos testes existentes
