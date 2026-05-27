# Roadmap Wagtail — TerraLab IEB
> Análise completa + propostas organizadas por sprint

---

## Contexto

O TerraLab IEB usa Wagtail 6.x como backbone editorial, mas o potencial está
subutilizado: existe uma `HomePage` editável e um snippet `PecaComunicacao` com
rascunho/versionamento, mas editores têm pouca autonomia e não há páginas para
conteúdo além da homepage. Os templates de monitoramento e relatórios são todos
hardcoded em `ieb/views.py` + HTML estático.

**Objetivo do roadmap:** transformar o Wagtail no centro de gestão editorial e
de visualização do sistema — sem precisar de desenvolvedor para atualizar
conteúdo, reorganizar relatórios ou ajustar fluxos de aprovação.

---

## Estado Atual — O que está feito

| Componente | Status |
|---|---|
| `HomePage` com StreamField (cards, links, texto) | ✅ |
| `PecaComunicacao` snippet (DraftState + Revision) | ✅ |
| `AtividadeRegistroViewSet` (edição narrativa no `/cms/`) | ✅ |
| Wagtail Admin em `/cms/`, redirects middleware ativo | ✅ |
| `wagtail.contrib.forms`, `wagtail.embeds`, `taggit` instalados | ✅ (não usados) |
| Block templates (`action_card.html`, etc.) | ❌ arquivos vazios |
| Imagem customizada, busca configurada | ❌ padrão |
| Permissões por grupo, branding do admin | ❌ |

---

## Roadmap

---

### SPRINT 0 — Fundação (fazer antes de usar em produção)
> Sem esses itens, funcionalidades futuras ficam frágeis ou precisarão de
> migrações complexas depois.

---

#### S0-1 · Templates dos Blocks da Homepage
**Arquivos:** `src/home/templates/home/blocks/action_card.html`,
`card_section.html`, `secondary_link.html`

**Ganho de gestão:** A equipe editorial pode reordenar e editar cards de acesso
rápido na homepage sem abrir o código. Cada block tem seu template isolado e
pode ser reutilizado em outras páginas futuras sem copiar HTML.

**Ganho de UX:** O editor vê exatamente o que vai aparecer via Page Preview do
Wagtail — antes de salvar.

---

#### S0-2 · Modelo de Imagem Customizado
**Arquivo:** `src/ieb_project/settings.py` + novo model em `src/cms/models.py`

```python
class ImagemIEB(AbstractImage):
    legenda    = CharField(max_length=255, blank=True)
    atribuicao = CharField(max_length=255, blank=True,
                           help_text='Ex: © Comunidade Kayapó / IEB 2024')
    fonte      = URLField(blank=True)
    admin_form_fields = Image.admin_form_fields + ['legenda', 'atribuicao', 'fonte']

WAGTAILIMAGES_IMAGE_MODEL = 'cms.ImagemIEB'
```

**Ganho de gestão:** Fotos de territórios indígenas têm atribuição correta (quem
tirou, de que comunidade) — necessário para uso ético e legal do acervo. A
legenda aparece automaticamente nos relatórios.

**Ganho de UX:** Editor vê no chooser de imagem os campos de contexto. Focal
point integrado (arrastar ponto de foco) garante que o rosto principal nunca é
cortado no thumbnail.

> ⚠️ **Fazer agora:** mudar o modelo de imagem depois que houver fotos no banco
> exige migração de dados complexa. É o item de maior risco se adiado.

---

#### S0-3 · Backend de Busca PostgreSQL
**Arquivo:** `src/ieb_project/settings.py`

```python
WAGTAILSEARCH_BACKENDS = {
    'default': {'BACKEND': 'wagtail.search.backends.database'}
}
```

Adicionar `search_fields` em `PecaComunicacao` e `AtividadeRegistro`.

**Ganho de gestão:** Coordenadores encontram registros narrativos por palavra-chave
no `/cms/` sem filtrar manualmente por projeto/data.

**Ganho de UX:** A barra de busca do Wagtail Admin passa a funcionar de verdade.

---

#### S0-4 · Catálogos Geográficos e Projetos como Snippets com Autocomplete
**Arquivo:** `src/ieb/models.py` — adicionar `@register_snippet` e `search_fields`
em `TIs`, `UC`, `PA`, `TUC`, `Projeto`, `OIsRegional`

```python
@register_snippet
class TIs(models.Model):
    ...
    autocomplete_search_field = 'nome'
    search_fields = [index.SearchField('nome'), index.FilterField('uf')]
    panels = [FieldPanel('nome'), FieldPanel('uf'), ...]
```

**Ganho de gestão:** Projetos e territórios ficam gerenciáveis no `/cms/` sem
precisar acessar o Django Admin (`/admin/`). Coordenadores sem acesso técnico
podem manter o cadastro.

**Ganho de UX:** Todos os campos chooser do sistema (blocks, formulários, snippets)
viram **busca por nome** em vez de dropdown de 500+ itens — crucial para catálogos
grandes como TIs e UCs.

---

#### S0-5 · Reindexação de Busca via Signals
**Arquivo:** `src/ieb/signals.py` (já existe)

```python
from wagtail.search.signal_handlers import index_object

@receiver(post_save, sender=AtividadeRegistro)
def reindexar_registro(sender, instance, **kwargs):
    index_object(instance)
```

**Ganho de gestão:** A busca no admin reflete sempre o estado atual dos dados —
sem precisar rodar `manage.py update_index` manualmente.

**Ganho de UX:** Transparente para o usuário; o sistema simplesmente funciona.

---

#### S0-6 · `inspect_view_enabled` no AtividadeRegistroViewSet
**Arquivo:** `src/ieb/wagtail_hooks.py` — uma linha

```python
class AtividadeRegistroViewSet(SnippetViewSet):
    inspect_view_enabled = True   # ← só isso
```

**Ganho de gestão:** Coordenadores e diretores podem abrir um registro no `/cms/`
em modo somente-leitura sem risco de alterar dados. Ótimo para revisão antes de
aprovação.

**Ganho de UX:** Botão "Inspecionar" na listagem — visual limpo, sem campos
editáveis, sem botão "Salvar" confundindo.

---

### SPRINT 1 — Admin Editorial
> Transformar o `/cms/` num ambiente de trabalho real para a equipe.

---

#### S1-1 · Branding do `/cms/`
**Arquivo:** `src/cms/wagtail_hooks.py` (criar)

```python
@hooks.register('insert_global_admin_css')
def branding_ieb():
    return '<style>:root { --w-color-primary: #8c4a10; --w-color-secondary: #d26b16; }</style>'
```

**Ganho de gestão:** A equipe reconhece a ferramenta como parte do TerraLab —
não como uma ferramenta genérica. Ajuda na adoção e no treinamento.

**Ganho de UX:** Logo IEB no canto superior esquerdo, cores marrom/laranja do
projeto em vez do azul padrão do Wagtail.

---

#### S1-2 · Grupos e Permissões
**Como:** Fixtures ou management command criando grupos Django + permissões
Wagtail por ContentType.

| Grupo | Pode fazer |
|---|---|
| `campo` | Editar narrativa dos próprios registros de atividade |
| `editores_cms` | Criar/editar/publicar PecaComunicacao, gerenciar imagens |
| `coordenadores` | Tudo do editor + editar homepage, ver todos os registros |

**Ganho de gestão:** Controle fino de quem pode publicar o quê. Equipe de campo
não acessa peças editoriais; editores não alteram dados de indicadores.

**Ganho de UX:** Cada perfil vê só o que é relevante para ele no menu do `/cms/`.

---

#### S1-3 · `PerfilUsuario` — vínculo usuário ↔ equipe/projeto
**Arquivo:** `src/ieb/models.py` + migração

```python
class PerfilUsuario(models.Model):
    user           = models.OneToOneField(User, on_delete=CASCADE, related_name='perfil')
    equipe         = models.ForeignKey(EquipeProjeto, null=True, blank=True, on_delete=SET_NULL)
    projeto_padrao = models.ForeignKey(Projeto, null=True, blank=True, on_delete=SET_NULL)
```

Atualizar `AtividadeRegistroViewSet.get_queryset()`:
```python
def get_queryset(self):
    qs = super().get_queryset()
    if hasattr(self.request.user, 'perfil') and self.request.user.perfil.projeto_padrao:
        return qs.filter(projeto=self.request.user.perfil.projeto_padrao)
    return qs
```

**Ganho de gestão:** Filtro automático de registros por projeto — técnico de campo
do Projeto DANIDA só vê registros do DANIDA. Sem configuração manual de filtros.

**Ganho de UX:** O formulário de registro (`/ieb/atividade_registro/v2/`) pode
pré-selecionar projeto e equipe a partir do perfil, reduzindo etapas.

---

#### S1-4 · `RevisionMixin` + `DraftStateMixin` para `AtividadeRegistro`
**Arquivo:** `src/ieb/models.py` + `src/ieb/wagtail_hooks.py`

```python
class AtividadeRegistro(DraftStateMixin, RevisionMixin, models.Model):
    ...
    latest_revision = models.ForeignKey(
        'wagtailcore.Revision', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='+'
    )
```

**Ganho de gestão:** Histórico completo de quem editou qual narrativa e quando.
Revert de edições indevidas. Rascunho salvo sem publicar — coordenador revisa
antes de tornar oficial.

**Ganho de UX:** Botão "Salvar rascunho" no editor. Aba "Histórico" mostra linha
do tempo de edições com diff. Confiança para editar sem medo de perder dados.

---

#### S1-5 · `LockableMixin` para `AtividadeRegistro`
**Arquivo:** `src/ieb/models.py` (junto com S1-4)

```python
class AtividadeRegistro(LockableMixin, DraftStateMixin, RevisionMixin, models.Model):
```

**Ganho de gestão:** Quando coordenador abre um registro para revisão, o sistema
trava. Fim de conflito de edição simultânea onde dois editores salvam versões
diferentes.

**Ganho de UX:** Banner amarelo: "Bloqueado por Ana Lima até 15:30 — você pode
solicitar desbloqueio". Sem perda silenciosa de edições.

---

### SPRINT 2 — Fluxo de Aprovação Editorial
> Wagtail Workflow — o recurso mais impactante para gestão de uma ONG.

---

#### S2-1 · Wagtail Workflow para `AtividadeRegistro`
**Como:** Criar Tasks e Workflows via interface do Wagtail Admin ou fixture.

```
Fluxo "Narrativa de Campo":
  Tarefa 1: "Revisão do Coordenador"  → grupo: coordenadores
  Tarefa 2: "Aprovação Editorial"     → grupo: editores_cms  (opcional)
```

**Ganho de gestão:** O processo de revisão fica dentro do sistema — sem trocas
de e-mail, sem planilha de controle, sem "você já revisou o relatório de março?".
O admin mostra exatamente quais narrativas aguardam revisão de cada coordenador.

**Ganho de UX:** Técnico de campo clica "Enviar para revisão". Coordenador recebe
notificação, abre, lê, comenta inline, aprova ou devolve com feedback. Tudo
rastreado com data e nome.

---

#### S2-2 · Wagtail Workflow para `PecaComunicacao`
**Como:** Segundo workflow com aprovação da diretoria.

```
Fluxo "Comunicação Institucional":
  Tarefa 1: "Revisão do Coordenador de Comunicação" → grupo: coordenadores
  Tarefa 2: "Aprovação da Diretoria"                → grupo: diretoria (novo grupo)
```

**Ganho de gestão:** Boletins e histórias de impacto passam por aprovação formal
antes de publicar — necessário para comunicação institucional de uma ONG com
múltiplos financiadores.

**Ganho de UX:** Status visual na listagem: "Em revisão", "Aguardando diretoria",
"Publicado". O editor sabe exatamente onde cada peça está no fluxo.

---

#### S2-3 · Notificação por e-mail ao publicar
**Arquivo:** `src/cms/wagtail_hooks.py`

```python
@hooks.register('after_publish_snippet')
def notificar_publicacao(request, instance):
    if isinstance(instance, PecaComunicacao):
        enviar_email_nova_peca.delay(instance.pk)  # task Celery existente
```

**Ganho de gestão:** Equipe é notificada automaticamente quando conteúdo é
publicado — sem precisar checar o sistema manualmente.

**Ganho de UX:** E-mail com título, data e link direto para a peça publicada.

---

### SPRINT 3 — Configurações e Conteúdo Estruturado
> Dados institucionais editáveis e conteúdo de comunicação publicável.

---

#### S3-1 · `wagtail.contrib.settings` — Configurações Institucionais
**Arquivo:** `src/ieb_project/settings.py` + `src/cms/models.py`

```python
@register_setting
class ConfiguracaoIEB(BaseSiteSetting):
    cnpj          = CharField(max_length=18)
    email_contato = EmailField()
    instagram     = URLField(blank=True)
    linkedin      = URLField(blank=True)
    missao        = RichTextField(blank=True)
    logo          = ForeignKey('cms.ImagemIEB', null=True, on_delete=SET_NULL)
```

Uso em templates: `{{ settings.cms.ConfiguracaoIEB.email_contato }}`

**Ganho de gestão:** CNPJ, e-mail de contato, links de redes sociais e texto
da missão são mantidos pela equipe no `/cms/` sem abrir código ou PR. Uma mudança
de e-mail não precisa de deploy.

**Ganho de UX:** Painel "Configurações" no menu do Wagtail Admin — simples,
fields bem nomeados.

---

#### S3-2 · `ComunicacaoIndexPage` + `ComunicacaoDetailPage`
**Arquivo:** `src/cms/models.py`

```
HomePage (/)
└── ComunicacaoIndexPage (/comunicacao/)      ← lista paginada + filtros
    ├── ComunicacaoDetailPage (/comunicacao/relatorio-anual-2024/)
    └── ComunicacaoDetailPage (/comunicacao/boletim-amazonia-01/)
```

A `IndexPage` tem campo de texto editorial + lista automática de subpáginas.
A `DetailPage` replica os campos de `PecaComunicacao` mas como página Wagtail
(URL própria, SEO, preview, redirects automáticos).

**Ganho de gestão:** Relatórios e boletins ganham URLs permanentes compartilháveis
com financiadores. O Wagtail cuida dos redirects se a URL mudar. Sem gerenciar
links manualmente.

**Ganho de UX:** Editor cria uma peça diretamente no Wagtail Explorer com
drag-and-drop de ordem. Preview antes de publicar mostra exatamente como o
financiador vai ver.

---

#### S3-3 · `typed_table_block` para Tabelas de Indicadores e Orçamento
**Disponível em** `wagtail.contrib.typed_table_block` (sem instalação extra)

```python
from wagtail.contrib.typed_table_block.blocks import TypedTableBlock

('tabela_metas', TypedTableBlock([
    ('indicador',   blocks.CharBlock()),
    ('meta',        blocks.DecimalBlock()),
    ('realizado',   blocks.DecimalBlock()),
    ('percentual',  blocks.CharBlock()),
    ('observacao',  blocks.CharBlock()),
], label='Tabela de Metas'))
```

**Ganho de gestão:** Tabelas de "meta vs. realizado" nos relatórios são editáveis
pelo coordenador sem HTML. Colunas tipadas garantem formatação numérica correta.

**Ganho de UX:** Interface de tabela diretamente no editor de blocos — adicionar
linhas, reordenar colunas. Substitui tabelas hardcoded nos templates de relatório.

---

#### S3-4 · `GaleriaBlock` — Imagens Wagtail em StreamFields
**Arquivo:** `src/cms/models.py` (block reutilizável em todos os StreamFields)

```python
class GaleriaBlock(blocks.StructBlock):
    titulo  = blocks.CharBlock(required=False)
    imagens = blocks.ListBlock(ImageChooserBlock())
    colunas = blocks.ChoiceBlock(choices=[('2','2'),('3','3'),('4','4')], default='3')

    class Meta:
        template = 'cms/blocks/galeria.html'
        icon = 'image'
```

**Ganho de gestão:** Substituição do `AtividadeRegistroFoto` (PIL manual, sem
metadados) por imagens gerenciadas pelo Wagtail — com legenda, atribuição,
focal point e renditions responsivos.

**Ganho de UX:** Editor escolhe imagens do banco de mídia do Wagtail, arrasta
para reordenar, e vê preview da galeria no editor. Sem upload de fotos avulsas
sem contexto.

---

### SPRINT 4 — Páginas Híbridas (editorial + dados dinâmicos)
> O padrão mais poderoso do Wagtail para este projeto: páginas onde a *estrutura
> narrativa* é editável no CMS e os *dados* vêm do banco automaticamente.

---

#### S4-1 · `TerritórioBlock` — dados vivos de TIs/UCs/PAs
**Arquivo:** `src/cms/models.py` (bloco do StreamField)

```python
class TerritórioBlock(blocks.StructBlock):
    territorio = SnippetChooserBlock(TIs)
    contexto   = blocks.RichTextBlock(required=False, label='Texto editorial')

    def get_context(self, value, parent_context=None):
        ctx = super().get_context(value, parent_context)
        t = value['territorio']
        ctx['area_fmt']  = f"{t.area:,.0f} ha"
        ctx['municipio'] = t.municipio
        return ctx

    class Meta:
        template = 'cms/blocks/territorio.html'
```

**Ganho de gestão:** Relatórios sobre territórios específicos sempre mostram dados
atualizados (área, fase, município) sem reeditar o texto. Se a fase de homologação
de uma TI mudar no banco, todos os relatórios que a referenciam atualizam
automaticamente.

**Ganho de UX:** Editor arrastra o block, busca "Belo Monte" no chooser e escreve
o contexto editorial abaixo. O card de dados geográficos é gerado automaticamente.

---

#### S4-2 · `DestaqueIndicadorBlock` — meta vs. realizado editável
**Arquivo:** `src/cms/models.py`

```python
class DestaqueIndicadorBlock(blocks.StructBlock):
    meta           = SnippetChooserBlock('ieb.Meta')
    label_override = blocks.CharBlock(required=False, label='Rótulo personalizado')
    cor            = blocks.ChoiceBlock(choices=[('verde','Verde'),('laranja','Laranja'),('marrom','Marrom')])

    def get_context(self, value, parent_context=None):
        ctx = super().get_context(value, parent_context)
        ctx['percentual'] = value['meta'].percentual   # @property já existe
        ctx['realizado']  = value['meta'].realizado    # @property já existe
        ctx['meta_valor'] = value['meta'].meta
        return ctx
```

**Ganho de gestão:** Coordenador monta um relatório escolhendo quais indicadores
destacar — o número `realizado` e `%` atualiza automaticamente conforme novos
registros são lançados. O relatório nunca fica desatualizado.

**Ganho de UX:** Block visual tipo "número de destaque" — editor escolhe o
indicador, o valor grande aparece no preview sem abrir uma planilha.

---

#### S4-3 · `RegistrosPage` com `RoutablePageMixin`
**Arquivo:** `src/cms/models.py` (ou novo app `relatorios`)

```python
from wagtail.contrib.routable_page.models import RoutablePageMixin, path

class RegistrosPage(RoutablePageMixin, Page):
    intro = RichTextField()

    @path('')
    def lista(self, request):
        registros = AtividadeRegistro.objects.order_by('-data_inicio')
        return self.render(request, {'registros': registros})

    @path('<int:pk>/')
    def detalhe(self, request, pk):
        r = get_object_or_404(AtividadeRegistro, pk=pk)
        return self.render(request, {'registro': r})

    @path('projeto/<int:projeto_id>/')
    def por_projeto(self, request, projeto_id):
        registros = AtividadeRegistro.objects.filter(projeto_id=projeto_id)
        return self.render(request, {'registros': registros})
```

**Ganho de gestão:** A URL `/registros/` vira um nó no Wagtail — pode ser movida,
renomeada, e o `RedirectMiddleware` (já ativo) cuida das URLs antigas
automaticamente. O texto de introdução da página é editável.

**Ganho de UX:** Substitui `ieb/urls.py` + `ieb/views.py` para visualização de
registros por um padrão CMS — sem perder as URLs amigáveis por projeto.

---

#### S4-4 · `DashboardProjetoPage` — substitui `dash_danida.html` e futuros
**Arquivo:** `src/cms/models.py`

```python
class DashboardProjetoPage(Page):
    projeto    = models.ForeignKey('ieb.Projeto', on_delete=PROTECT)
    introducao = StreamField([
        ('texto',       RichTextBlock()),
        ('galeria',     GaleriaBlock()),
        ('destaque',    DestaqueIndicadorBlock()),
        ('territorio',  TerritórioBlock()),
        ('tabela',      TypedTableBlock([...])),
    ])

    def get_context(self, request):
        ctx = super().get_context(request)
        ctx['metas']     = Meta.objects.filter(atividade__componente__projeto=self.projeto)
        ctx['registros'] = AtividadeRegistro.objects.filter(projeto=self.projeto)
        return ctx

    parent_page_types = ['home.HomePage']
    subpage_types     = ['cms.ComunicacaoIndexPage']
```

**Ganho de gestão:** Cada projeto ganha sua página de dashboard editável.
Coordenador do DANIDA edita o texto de apresentação, escolhe quais indicadores
destacar, adiciona fotos — sem tocar no template hardcoded `dash_danida.html`.
Novos projetos ganham dashboard em minutos.

**Ganho de UX:** O editor vê a página completa com Preview antes de publicar.
Textos narrativos, destaques numéricos e galeria de fotos são compostos via
drag-and-drop de blocks.

---

### SPRINT 5 — Expansão e Integrações

---

#### S5-1 · `RelatorioAnualPage` — substitui templates hardcoded de relatório
**Arquivo:** `src/cms/models.py`

StreamField rico com blocks especializados:
- `SecaoNarrativaBlock` (título + texto rico)
- `DestaqueNumericoBlock` (número grande + label)
- `GaleriaFotosBlock`
- `TerritórioBlock`
- `DestaqueIndicadorBlock`
- `TypedTableBlock` para orçamento
- `EmbedBlock` para vídeo de depoimento

**Ganho de gestão:** Relatórios anuais para financiadores (Moore, DANIDA, etc.)
são compostos pela equipe de comunicação sem desenvolvedor. Estrutura do relatório
muda a cada ano sem PR. Versões anteriores ficam no histórico de revisões.

**Ganho de UX:** Editor compõe o relatório como blocos — reordena seções,
adiciona/remove highlights, visualiza em Preview antes de enviar ao financiador.

---

#### S5-2 · `wagtail.contrib.forms` — Inscrição em Eventos/Formações
**Arquivo:** `src/cms/models.py`

```python
class EventoFormPage(AbstractEmailForm):
    intro         = RichTextField()
    agradecimento = RichTextField()
    content_panels = AbstractEmailForm.content_panels + [
        FieldPanel('intro'),
        InlinePanel('form_fields', label='Campos'),
        FieldPanel('agradecimento'),
        MultiFieldPanel([FieldPanel('to_address')], heading='Notificação'),
    ]
```

**Ganho de gestão:** Coordenador cria formulário de inscrição para uma formação
diretamente no `/cms/` — campos personalizados (nome, organização, TI de origem,
necessidade alimentar). Submissões ficam no banco e podem ser exportadas em CSV.

**Ganho de UX:** Zero código para criar um novo formulário. Confirmação automática
por e-mail para o inscrito via SMTP já configurado.

---

#### S5-3 · Wagtail API v2 — base para integrações futuras
**Arquivo:** `src/ieb_project/settings.py` + `urls.py`

```python
INSTALLED_APPS += ['wagtail.api.v2', 'rest_framework']

# urls.py
from wagtail.api.v2.router import WagtailAPIRouter
api_router = WagtailAPIRouter('wagtailapi')
api_router.register_endpoint('pages', PagesAPIViewSet)
api_router.register_endpoint('images', ImagesAPIViewSet)
urlpatterns += [path('api/v2/', api_router.urls)]
```

**Ganho de gestão:** Base para integrar com Metabase/PowerBI (dashboards de
gestão), QGIS (visualização de TIs/UCs no mapa), ou futura app mobile de campo.
A API usa a autenticação Django existente.

**Ganho de UX:** Dashboard executivo pode ser montado em Metabase apontando para
a API — gestores veem gráficos sem precisar acessar o sistema.

---

## Roadmap Visual

```
SPRINT 0 — Fundação (fazer ANTES de produção)
  S0-1  Templates dos blocks da homepage
  S0-2  ⚠️ Custom Image Model (risco se adiado)
  S0-3  Backend de busca PostgreSQL
  S0-4  Catálogos (TIs, Projeto, OIs) como Snippets + autocomplete
  S0-5  Reindexação de busca via signals
  S0-6  inspect_view_enabled no ViewSet

SPRINT 1 — Admin Editorial
  S1-1  Branding /cms/ (logo, cores IEB)
  S1-2  Grupos e permissões (campo, editores, coordenadores)
  S1-3  PerfilUsuario → filtros automáticos por projeto
  S1-4  RevisionMixin + DraftStateMixin no AtividadeRegistro
  S1-5  LockableMixin (sem edição simultânea)

SPRINT 2 — Fluxo de Aprovação
  S2-1  Wagtail Workflow para AtividadeRegistro
  S2-2  Wagtail Workflow para PecaComunicacao
  S2-3  Notificação por e-mail ao publicar (Celery)

SPRINT 3 — Configurações e Conteúdo Estruturado
  S3-1  wagtail.contrib.settings (ConfiguracaoIEB)
  S3-2  ComunicacaoIndexPage + ComunicacaoDetailPage
  S3-3  typed_table_block para tabelas de indicadores/orçamento
  S3-4  GaleriaBlock (imagens Wagtail, substitui PIL manual)

SPRINT 4 — Páginas Híbridas (editorial + dados vivos)
  S4-1  TerritórioBlock (dados TIs/UCs em qualquer StreamField)
  S4-2  DestaqueIndicadorBlock (meta vs. realizado ao vivo)
  S4-3  RegistrosPage com RoutablePageMixin
  S4-4  DashboardProjetoPage (substitui dash_danida.html e futuros)

SPRINT 5 — Expansão
  S5-1  RelatorioAnualPage (substitui templates hardcoded de relatório)
  S5-2  wagtail.contrib.forms (inscrição em eventos/formações)
  S5-3  Wagtail API v2 (base para Metabase, QGIS, app mobile)
```

---

## Arquivos Críticos por Sprint

| Sprint | Arquivo principal | Ação |
|---|---|---|
| S0 | `src/ieb_project/settings.py` | `WAGTAILIMAGES_IMAGE_MODEL`, `WAGTAILSEARCH_BACKENDS` |
| S0 | `src/home/templates/home/blocks/*.html` | Criar 3 templates |
| S0 | `src/ieb/models.py` | `@register_snippet` em TIs, UC, Projeto, OIs |
| S0 | `src/ieb/signals.py` | `index_object` nos post_save handlers |
| S0 | `src/ieb/wagtail_hooks.py` | `inspect_view_enabled = True` |
| S1 | `src/cms/wagtail_hooks.py` | Criar — branding + menus |
| S1 | `src/ieb/models.py` | `PerfilUsuario`, mixins no `AtividadeRegistro` |
| S2 | Wagtail Admin UI | Criar Tasks + Workflows via interface |
| S2 | `src/cms/wagtail_hooks.py` | Hook `after_publish_snippet` |
| S3 | `src/ieb_project/settings.py` | Adicionar `wagtail.contrib.settings` |
| S3 | `src/cms/models.py` | `ConfiguracaoIEB`, páginas de comunicação, blocks |
| S4 | `src/cms/models.py` | Blocks híbridos, RoutablePage, DashboardPage |
| S5 | `src/cms/models.py` | RelatorioAnualPage, EventoFormPage |
| S5 | `src/ieb_project/urls.py` | Wagtail API router |

---

## Verificação por Sprint

- **S0:** `manage.py migrate` sem erros; chooser de imagem mostra campos `legenda`/`atribuicao`; busca no admin retorna resultados; TIs aparecem como snippets no menu
- **S1:** Branding IEB visível no `/cms/`; usuário `campo` não vê PecaComunicacao no menu; `AtividadeRegistro` mostra aba "Histórico"
- **S2:** Criar registro → botão "Enviar para revisão" aparece; coordenador recebe e-mail; status muda para "Em revisão"
- **S3:** `{{ settings.cms.ConfiguracaoIEB.email_contato }}` renderiza em template; criar `ComunicacaoDetailPage` no Explorer funciona
- **S4:** Arrastar `TerritórioBlock` em uma página → card com dados da TI aparece no Preview; `DestaqueIndicadorBlock` mostra `realizado` e `percentual` corretos
- **S5:** Criar `EventoFormPage` → formulário disponível em `/eventos/...`; `/api/v2/pages/` retorna JSON
