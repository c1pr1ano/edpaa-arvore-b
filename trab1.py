# Trabalho Pratico 1 - EDPAA - 2026/2
# Aluno: Fabio Cipriano Soave
# Matricula: 2025230364

"""Interface de linha de comando do Trabalho Prático 1."""

import os
import sys

from arvore_b import ArvoreB


_MENSAGEM_ENCONTRADO = "O REGISTRO ESTA NA ARVORE!"
_MENSAGEM_AUSENTE = "O REGISTRO NAO ESTA NA ARVORE!"
_CABECALHO_ARVORE = "-- ARVORE B"


def _ler_entrada(caminho):
    """Le as linhas: ordem d, quantidade declarada e comandos da arvore."""
    with open(caminho, "r", encoding="utf-8") as arquivo:
        linhas = [linha.strip() for linha in arquivo if linha.strip()]

    if len(linhas) < 2:
        raise ValueError("O arquivo deve informar a ordem e a quantidade de operações.")

    ordem = int(linhas[0])
    quantidade_operacoes = int(linhas[1])
    if quantidade_operacoes < 0:
        raise ValueError("A quantidade de operações não pode ser negativa.")
    # Confere que o numero declarado corresponde aos comandos fornecidos.
    operacoes = linhas[2:]
    if len(operacoes) != quantidade_operacoes:
        raise ValueError("A quantidade de operações não corresponde ao arquivo.")

    return ordem, operacoes


def _interpretar_operacao(linha):
    """Converte I chave, registro; R chave; ou B chave em seus campos."""
    comando = linha[0]
    argumentos = linha[1:].strip()

    if comando == "I":
        partes = argumentos.split(",")
        if len(partes) != 2:
            raise ValueError("Inserção deve conter chave e registro.")
        return comando, int(partes[0].strip()), int(partes[1].strip())
    if comando in ("R", "B"):
        return comando, int(argumentos), None
    raise ValueError("Comando de operação inválido: {}.".format(comando))


def _formatar_nivel(nivel):
    """Concatena os nos de um nivel sem separadores entre colchetes."""
    return "".join(
        "[" + "".join("key: {}, ".format(chave) for chave in chaves) + "]"
        for chaves in nivel
    )


def _formatar_saida(resultados_busca, niveis):
    """Monta buscas e arvore com a pontuacao e as quebras do enunciado."""
    linhas = list(resultados_busca)
    if linhas:
        # Se houve buscas, separa suas mensagens do cabecalho por uma linha vazia.
        linhas.append("")
    linhas.append(_CABECALHO_ARVORE)
    # Cada tupla de nivel vira uma linha; os nos preservam virgulas e espacos finais.
    linhas.extend(_formatar_nivel(nivel) for nivel in niveis)
    return "\n".join(linhas) + "\n"


def _caminho_binario(caminho_saida):
    """Reserva um caminho distinto para o armazenamento binario persistente."""
    return os.path.abspath(os.fspath(caminho_saida) + ".arvore_b.bin")


def main(argumentos=None):
    """Executa as operacoes, persiste a arvore e grava a saida textual."""
    if argumentos is None:
        argumentos = sys.argv[1:]
    if len(argumentos) != 2:
        raise ValueError("Uso: python trab1.py <arquivo_entrada> <arquivo_saida>")

    caminho_entrada, caminho_saida = argumentos
    entrada_absoluta = os.path.normcase(os.path.abspath(caminho_entrada))
    saida_absoluta = os.path.normcase(os.path.abspath(caminho_saida))
    binario = _caminho_binario(caminho_saida)
    binario_normalizado = os.path.normcase(binario)
    if entrada_absoluta == saida_absoluta:
        raise ValueError("Os arquivos de entrada e saída devem ser diferentes.")
    if binario_normalizado in (entrada_absoluta, saida_absoluta):
        raise ValueError("O caminho do arquivo binário conflita com outro arquivo.")

    # Entrada textual, saida textual e arquivo binario tem caminhos separados.
    ordem, linhas_operacoes = _ler_entrada(caminho_entrada)
    operacoes = [_interpretar_operacao(linha) for linha in linhas_operacoes]

    # Cada execucao representa um caso novo; o binario desta execucao fica no disco.
    if os.path.exists(binario):
        if not os.path.isfile(binario):
            raise ValueError("O caminho reservado ao arquivo binário não é um arquivo.")
        os.remove(binario)

    resultados_busca = []
    # ArvoreB usa ArquivoB para ler/gravar nos e fecha o armazenamento ao sair.
    with ArvoreB(binario, ordem) as arvore:
        # Mantem a ordem das operacoes; somente buscas geram mensagens.
        for comando, chave, registro in operacoes:
            if comando == "I":
                arvore.inserir(chave, registro)
            elif comando == "R":
                arvore.remover(chave)
            else:
                resultado = arvore.buscar(chave)
                resultados_busca.append(
                    _MENSAGEM_ENCONTRADO
                    if resultado is not None
                    else _MENSAGEM_AUSENTE
                )

        niveis = arvore.percorrer_em_largura()

    conteudo = _formatar_saida(resultados_busca, niveis)
    with open(caminho_saida, "w", encoding="utf-8", newline="\n") as arquivo:
        arquivo.write(conteudo)


if __name__ == "__main__":
    main()
