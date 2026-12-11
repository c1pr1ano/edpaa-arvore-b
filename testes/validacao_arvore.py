# Trabalho Pratico 1 - EDPAA - 2026/2
# Aluno: Fabio Cipriano Soave
# Matricula: 2025230364

import struct

from no_b import REFERENCIA_AUSENTE


_FORMATO_ESTADO_NO = "<B"
_NO_INATIVO = 0
_NO_ATIVO = 1


def validar_arvore(caso, arvore, registros_esperados):
    ordem = arvore.get_ordem()
    arquivo = arvore._arquivo
    raiz = arvore.get_raiz()
    visitados = set()
    chaves_encontradas = {}
    profundidades_folhas = set()

    if not registros_esperados:
        caso.assertEqual(raiz, REFERENCIA_AUSENTE)
    else:
        caso.assertNotEqual(raiz, REFERENCIA_AUSENTE)

    def percorrer(identificador, limite_inferior, limite_superior, profundidade):
        caso.assertNotIn(identificador, visitados, "Ciclo ou filho repetido.")
        visitados.add(identificador)
        no = arquivo.ler_no(identificador)
        chaves = no.get_chaves()
        registros = no.get_registros()
        filhos = no.get_filhos()
        eh_raiz = identificador == raiz

        caso.assertEqual(len(chaves), len(registros))
        caso.assertEqual(tuple(sorted(chaves)), chaves)
        caso.assertEqual(len(set(chaves)), len(chaves))
        caso.assertLessEqual(len(chaves), ordem - 1)
        if eh_raiz:
            caso.assertGreaterEqual(len(chaves), 1)
        else:
            minimo = (ordem + 1) // 2 - 1
            caso.assertGreaterEqual(len(chaves), minimo)

        for chave, registro in zip(chaves, registros):
            if limite_inferior is not None:
                caso.assertGreater(chave, limite_inferior)
            if limite_superior is not None:
                caso.assertLess(chave, limite_superior)
            caso.assertNotIn(chave, chaves_encontradas)
            chaves_encontradas[chave] = registro

        if no.eh_folha():
            caso.assertEqual(filhos, ())
            profundidades_folhas.add(profundidade)
            return

        caso.assertEqual(len(filhos), len(chaves) + 1)
        for indice, filho in enumerate(filhos):
            inferior = limite_inferior if indice == 0 else chaves[indice - 1]
            superior = (
                limite_superior
                if indice == len(chaves)
                else chaves[indice]
            )
            percorrer(filho, inferior, superior, profundidade + 1)

    if raiz != REFERENCIA_AUSENTE:
        percorrer(raiz, None, None, 0)
        caso.assertEqual(len(profundidades_folhas), 1)
    caso.assertEqual(chaves_encontradas, registros_esperados)

    ativos = set()
    caminho = arquivo._caminho
    if arquivo.get_proximo_id():
        with open(caminho, "rb") as dados:
            for identificador in range(arquivo.get_proximo_id()):
                dados.seek(arquivo.offset_no(identificador))
                estado_bytes = dados.read(struct.calcsize(_FORMATO_ESTADO_NO))
                caso.assertEqual(len(estado_bytes), 1)
                estado = struct.unpack(_FORMATO_ESTADO_NO, estado_bytes)[0]
                caso.assertIn(estado, (_NO_INATIVO, _NO_ATIVO))
                if estado == _NO_ATIVO:
                    ativos.add(identificador)

    caso.assertEqual(visitados, ativos)
    caso.assertEqual(arquivo.get_quantidade_nos(), len(ativos))
