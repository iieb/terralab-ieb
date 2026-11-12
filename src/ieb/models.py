"""
Modelos do app IEB — divididos em submódulos para manter cada arquivo < 400 linhas.

Ordem de importação respeita a cadeia de dependências:
  movimento → projetos → indicadores → registros → áreas/resultados/produtos → saúde/educação
"""

# Ordem importa: cada módulo importa dos anteriores.
from .models_movimento import (  # noqa: F401
    OIsRegional, OIsLocal, OIRegLoc, TIs, Aldeia, Indigena, IGATI, TIsIGATI,
)
from .models_projetos import (  # noqa: F401
    Financiador, Instituicao, Equipe, MembroEquipe, Programa, Projeto,
    Componente, Atividade, EquipeProjeto, ProjetoOI, ProjetoTI,
    ProjetoIndicador, ProjetoIndicadorFin, AreaTematica, Subatividade,
    AtividadeAreaTematica, AtividadeOILocal, AtividadeOIRegional, AtividadeTI,
)
from .models_indicadores import (  # noqa: F401
    Indicador, IndicadorFinanciador, Meta, MetaFinanciador,
    FocoAtividadeConfig,
    INDICADOR_TIPO_CHOICES, SCORE_PLANO,
)
from .models_registros import (  # noqa: F401
    AtividadeRegistroAtivoManager, AtividadeRegistro,
    AtividadeRegistroFoto, AtividadeRegistroListaPresenca,
)
from .models_areas import (  # noqa: F401
    UC, PA, TUC, Area, AreasProtegidas,
)
from .models_resultados import (  # noqa: F401
    Pessoas, Lei, Leis, LeiHistorico, Organizacoes, Evento, Rede,
    PequenoProjeto, Fundo, FOCO_CHOICES,
    REDE_TIPO_CHOICES, FUNDO_TIPO_CHOICES,
)
from .models_produtos import (  # noqa: F401
    Plano, Planos, PlanoHistorico, Parceria, Parcerias, Mobilizados,
    Produto, Produtos, Contrato, Contratos, Modelo,
    AtividadeRegistroModelo, FormacaoIndigena,
    PARCERIA_TIPO_CHOICES, PRODUTO_TIPO_CHOICES,
)
from .models_saude_educacao import (  # noqa: F401
    CR, CTL, DSEI, Posto, Casai, Polo, AIS, Escola, Professores,
)
