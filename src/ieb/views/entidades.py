import json

from django.shortcuts import get_object_or_404, render
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required

from ..models import (
    Parceria, Produto, Contrato, Lei, LeiHistorico, Modelo,
)

__all__ = [
    'teste_parcerias_view', 'adicionar_parceria', 'adicionar_produto',
    'adicionar_contrato', 'atualizar_estado_contrato',
    'adicionar_lei', 'atualizar_situacao_lei', 'adicionar_modelo',
]

@login_required
def teste_parcerias_view(request):
    parcerias = Parceria.objects.all()
    return render(request, 'teste_parcerias.html', {'parcerias': parcerias})


@login_required
def adicionar_parceria(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Erro ao processar a solicitação JSON"}, status=400)

        nome = data.get("nome")
        tipo = data.get("tipo")
        if nome and tipo:
            nova_parceria = Parceria.objects.create(nome=nome, tipo=tipo)
            return JsonResponse({"id": nova_parceria.id, "nome": nova_parceria.nome, "tipo": nova_parceria.tipo})
        else:
            return JsonResponse({"error": "Nome e tipo não fornecidos"}, status=400)
    return JsonResponse({"error": "Método não permitido"}, status=405)


@login_required
def adicionar_produto(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Erro ao processar a solicitação JSON"}, status=400)

        nome = data.get("nome")
        if nome:
            novo_produto = Produto.objects.create(nome=nome)
            return JsonResponse({"id": novo_produto.id, "nome": novo_produto.nome})
        else:
            return JsonResponse({"error": "Nome não fornecido"}, status=400)
    return JsonResponse({"error": "Método não permitido"}, status=405)


@login_required
def adicionar_contrato(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Erro ao processar a solicitação JSON"}, status=400)

        nome = data.get("nome")
        estado = data.get("estado")
        produtos_ids = data.get("produtos", [])

        if nome and estado:
            novo_contrato = Contrato.objects.create(nome=nome, estado=estado)
            if produtos_ids:
                novo_contrato.produtos.set(produtos_ids)
            return JsonResponse({
                "id": novo_contrato.id,
                "nome": novo_contrato.nome,
                "estado": novo_contrato.get_estado_display(),
                "produtos": list(novo_contrato.produtos.values('id', 'nome'))
            })
        else:
            return JsonResponse({"error": "Nome e estado não fornecidos"}, status=400)
    return JsonResponse({"error": "Método não permitido"}, status=405)


@login_required
def atualizar_estado_contrato(request):
    # W1-T4: restrito a admin/staff (catálogo)
    if not request.user.is_staff:
        return JsonResponse({"error": "Apenas administradores podem alterar estado de contratos."}, status=403)
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            contrato_id = data.get('contrato_id')
            novo_estado = data.get('estado')

            contrato = get_object_or_404(Contrato, id=contrato_id)

            # Atualizar o estado atual do contrato
            contrato.estado = novo_estado
            contrato.save()

            return JsonResponse({"success": True})
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})
    return JsonResponse({"error": "Método não permitido"}, status=405)


@login_required
def adicionar_lei(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Erro ao processar a solicitação JSON"}, status=400)

        nome = data.get("nome")
        tipo = data.get("tipo")
        situacao = data.get("situacao")

        if nome and tipo and situacao:
            nova_lei = Lei.objects.create(nome=nome, tipo=tipo, situacao=situacao)
            return JsonResponse({
                "id": nova_lei.id,
                "nome": nova_lei.nome,
                "tipo": nova_lei.tipo,
                "situacao": nova_lei.situacao,
            })
        else:
            return JsonResponse({"error": "Dados incompletos"}, status=400)
    return JsonResponse({"error": "Método não permitido"}, status=405)


@login_required
def atualizar_situacao_lei(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            lei_id = data.get('lei_id')
            nova_situacao = data.get('situacao')

            lei = get_object_or_404(Lei, id=lei_id)
            situacao_anterior = lei.situacao

            # Atualizar a situação atual da lei
            lei.situacao = nova_situacao
            lei.save()

            # Registrar no histórico (se o modelo LeiHistorico estiver sendo usado)
            LeiHistorico.objects.create(
                lei=lei,
                situacao_anterior=situacao_anterior,
                situacao_nova=nova_situacao,
                usuario=request.user  # Ajuste conforme necessário
            )

            return JsonResponse({"success": True})
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})
    return JsonResponse({"error": "Método não permitido"}, status=405)


@login_required
def adicionar_modelo(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            nome = data.get("nome")
            if nome:
                novo_modelo = Modelo.objects.create(nome=nome)
                return JsonResponse({"id": novo_modelo.id, "nome": novo_modelo.nome})
            else:
                return JsonResponse({"error": "Nome não fornecido"}, status=400)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Erro ao processar a solicitação JSON"}, status=400)
    return JsonResponse({"error": "Método não permitido"}, status=405)
