from django import forms
from .models import AtividadeRegistro, Meta, Indicador, Projeto, Subatividade, TIs

class AtividadeRegistroForm(forms.ModelForm):
    indicadores = forms.ModelMultipleChoiceField(
        queryset=Indicador.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=False
    )

    # Adicionando o campo de e-mail da organização
    # F4 (A1 v2.1): email_organizacao nullable no modelo, não é obrigatório para rascunho
    email_organizacao = forms.EmailField(
        label='E-mail da Organização',
        required=False,
        widget=forms.EmailInput(attrs={'placeholder': 'Digite o e-mail da organização'})
    )

    # D12+D13: Checkbox "É terra indígena?" + selects de região/TI
    eh_terra_indigena = forms.BooleanField(
        label='É terra indígena?', required=False,
    )
    regiao_ti = forms.ChoiceField(
        label='Região', required=False,
        choices=[('', 'Selecione a região')],
    )
    ti_selecionada = forms.CharField(  # P1-B: CharField, não ChoiceField
        required=False, widget=forms.HiddenInput(),
    )

    class Meta:
        model = AtividadeRegistro
        fields = [
            'projeto', 'componente', 'atividade', 'subatividade', 'equipe_projeto',
            'data_inicio', 'data_final', 'desafios', 'propostas',
            'sucesso', 'melhores_praticas', 'equipe_adicional',
            'descricao', 'local', 'comentarios',
            'email_organizacao',
            'subatividade_outro',
            'sem_controle_lista',
            'eh_terra_indigena', 'regiao_ti', 'ti_selecionada',
        ]
        widgets = {
            'data_inicio': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'data_final': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'equipe_adicional': forms.CheckboxSelectMultiple,
            'subatividade_outro': forms.TextInput(attrs={
                'placeholder': 'Descreva a subatividade realizada',
            }),
            'desafios': forms.Textarea(attrs={'maxlength': 255}),
            'propostas': forms.Textarea(attrs={'maxlength': 255}),
            'sucesso': forms.Textarea(attrs={'maxlength': 255}),
            'melhores_praticas': forms.Textarea(attrs={'maxlength': 255}),
            'descricao': forms.Textarea(),
            'comentarios': forms.Textarea(attrs={'maxlength': 255}),
            'local': forms.Textarea(attrs={'maxlength': 255}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['projeto'].required = True
        self.fields['projeto'].queryset = Projeto.objects.all()  # Certifique-se de que há Projetos no banco de dados
        self.fields['projeto'].widget = forms.Select()
        # F4 (A1 v2.1): campos nullable no modelo (para rascunho) não devem ser
        # required=True aqui. A validação completa fica só no "Finalizar".
        # Antes: componente/atividade/data_inicio/data_final/descricao/local eram required=True,
        # o que renderizava `required` no HTML e bloqueava o "Salvar Rascunho" mesmo com
        # `novalidate` no form em alguns navegadores.
        self.fields['componente'].required = False
        self.fields['atividade'].required = False
        self.fields['subatividade'].required = False
        if 'atividade' in self.data:
            try:
                atividade_id = int(self.data.get('atividade'))
                self.fields['subatividade'].queryset = Subatividade.objects.filter(atividade_id=atividade_id)
            except (ValueError, TypeError):
                self.fields['subatividade'].queryset = Subatividade.objects.none()
        elif self.instance.pk and self.instance.atividade_id:
            self.fields['subatividade'].queryset = Subatividade.objects.filter(atividade_id=self.instance.atividade_id)
        else:
            self.fields['subatividade'].queryset = Subatividade.objects.none()
        self.fields['equipe_projeto'].required = False
        # F4 (A1 v2.1): datas nullable para rascunho — validação só no finalizar
        self.fields['data_inicio'].required = False
        self.fields['data_final'].required = False
        self.fields['descricao'].required = False
        self.fields['local'].required = False
        # D06: subatividade_outro — opcional, texto livre
        self.fields['subatividade_outro'].required = False
        self.fields['subatividade_outro'].label = 'Qual subatividade?'
        # D08: sem_controle_lista — opcional, booleano
        self.fields['sem_controle_lista'].required = False
        # D07: minlength HTML5 + atualizar help_text com mínimo explícito
        self.fields['descricao'].widget.attrs.update({
            'placeholder': 'Ex.: Reunião com lideranças da TI Yanomami sobre demarcação. Participaram 12 pessoas. Discutimos encaminhamentos para o relatório de impacto ambiental.',
            'minlength': 80,
        })
        self.fields['descricao'].help_text = (
            'Descreva a atividade — mínimo de 80 caracteres. '
            'Inclua: o que foi feito, público participante, '
            'principais resultados e observações relevantes.'
        )
        self.fields['local'].widget.attrs.update({
        'placeholder': 'Indique o local em que a atividade foi realizada. Aldeia - Terra Indígena'
    })
        self.fields['comentarios'].widget.attrs.update({
        'placeholder': 'Comente algo relevante sobre a realização da atividade'
    })

        # D12+D13: popular choices de regiao_ti dinamicamente do BD
        regioes = TIs.objects.exclude(regiao='').values_list('regiao', flat=True).distinct().order_by('regiao')
        self.fields['regiao_ti'].choices = [('', 'Selecione a região')] + [(r, r) for r in regioes]
        self.fields['desafios'].widget.attrs.update({
        'placeholder': 'Algum desafio encontrado? Comente aqui...'
    })
        self.fields['propostas'].widget.attrs.update({
        'placeholder': 'Alguma proposta a sugerir? Comente aqui...'
    })
        self.fields['sucesso'].widget.attrs.update({
        'placeholder': 'História de sucesso a compartilhar? Comente aqui...'
    })
        self.fields['melhores_praticas'].widget.attrs.update({
        'placeholder': 'Alguma boa prática a compartilhar? Comente aqui...'
    })

  
  
        if 'atividade' in self.data:
            try:
                atividade_id = int(self.data.get('atividade'))
                self.fields['indicadores'].queryset = Indicador.objects.filter(meta__atividade_id=atividade_id).distinct()
            except (ValueError, TypeError):
                pass
        elif self.instance.pk and self.instance.atividade_id:
            self.fields['indicadores'].queryset = self.instance.atividade.meta_set.all()

    def clean(self):
        cleaned_data = super().clean()

        # D06: 'outro' não é FK válida — limpar subatividade e usar subatividade_outro
        subatividade = cleaned_data.get('subatividade')
        if subatividade is None and self.data.get('subatividade') == 'outro':
            # subatividade FK falha validação quando valor é 'outro'
            # O texto da subatividade real está em subatividade_outro
            cleaned_data.pop('subatividade', None)
            self.errors.pop('subatividade', None)

        # D12+D13: Se eh_terra_indigena, buscar TI e preencher local
        if cleaned_data.get('eh_terra_indigena'):
            ti_id = cleaned_data.get('ti_selecionada')
            if not ti_id:
                self.add_error('ti_selecionada', 'Selecione uma Terra Indígena.')
            else:
                try:
                    ti = TIs.objects.get(id=int(ti_id))
                    regiao_submetida = cleaned_data.get('regiao_ti') or ''
                    # P1-3 FIX: verificar consistência região ↔ TI
                    if ti.regiao and regiao_submetida and ti.regiao != regiao_submetida:
                        self.add_error('ti_selecionada', 'A Terra Indígena não pertence à região selecionada.')
                    else:
                        regiao = ti.regiao or regiao_submetida
                        cleaned_data['local'] = f"{ti.nome} — TI ({regiao})" if regiao else f"{ti.nome} — TI"
                except (TIs.DoesNotExist, ValueError):
                    self.add_error('ti_selecionada', 'Terra Indígena inválida.')

        data_inicio = cleaned_data.get('data_inicio')
        data_final = cleaned_data.get('data_final')

        if data_inicio and data_final:
            if data_inicio > data_final:
                self.add_error('data_final', 'A data final não pode ser anterior à data de início.')

        return cleaned_data
