# Trabalho Pratico 1 - EDPAA - 2026/2
# Aluno: Fabio Cipriano Soave
# Matricula: 2025230364

import os
import random
import tempfile
import unittest

from arquivo_b import ArquivoB
from arvore_b import ArvoreB
from no_b import NoB, REFERENCIA_AUSENTE
from validacao_arvore import validar_arvore


_DIRETORIO_PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TesteRemocaoArvoreB(unittest.TestCase):
    def setUp(self):
        self._temporario = tempfile.TemporaryDirectory()
        self.caminho = os.path.join(self._temporario.name, "arvore.bin")

    def tearDown(self):
        self._temporario.cleanup()

    def criar_arvore(self, ordem, chaves, registros=None):
        if registros is None:
            registros = {chave: chave * 10 + 3 for chave in chaves}
        arvore = ArvoreB(self.caminho, ordem)
        for chave in chaves:
            arvore.inserir(chave, registros[chave])
        validar_arvore(self, arvore, registros)
        return arvore

    def remover_e_validar(self, arvore, esperados, chave, resultado=True):
        self.assertIs(arvore.remover(chave), resultado)
        if resultado:
            del esperados[chave]
        validar_arvore(self, arvore, esperados)

    def test_remover_de_arvore_vazia_e_chave_inexistente(self):
        arvore = ArvoreB(self.caminho, 4)
        self.assertFalse(arvore.remover(10))
        self.assertTrue(arvore.esta_vazia())
        self.assertFalse(os.path.exists(self.caminho))
        arvore.inserir(10, 100)
        esperados = {10: 100}
        self.remover_e_validar(arvore, esperados, 99, False)
        self.assertEqual(arvore.buscar(10), 100)
        arvore.fechar()

    def test_remove_de_folha_sem_underflow(self):
        arvore = self.criar_arvore(4, [10, 20, 30])
        esperados = {10: 103, 20: 203, 30: 303}
        self.remover_e_validar(arvore, esperados, 20)
        self.assertEqual(arvore.buscar(10), 103)
        self.assertIsNone(arvore.buscar(20))
        arvore.fechar()

    def test_remove_de_folha_com_underflow_e_funde(self):
        arvore = self.criar_arvore(3, [1, 10, 11])
        esperados = {1: 13, 10: 103, 11: 113}
        ids_antes = arvore._arquivo.get_proximo_id()
        self.remover_e_validar(arvore, esperados, 1)
        self.assertEqual(arvore.get_raiz(), 0)
        self.assertEqual(arvore._arquivo.get_quantidade_nos(), 1)
        self.assertGreater(ids_antes, arvore._arquivo.get_quantidade_nos())
        self.assertEqual(arvore._arquivo.ler_no(arvore.get_raiz()).get_chaves(), (10, 11))
        arvore.fechar()

    def test_remove_chave_interna_por_predecessor_e_preserva_registro(self):
        arvore = self.criar_arvore(4, [20, 5, 10, 30])
        esperados = {20: 203, 5: 53, 10: 103, 30: 303}
        self.remover_e_validar(arvore, esperados, 20)
        self.assertEqual(arvore.buscar(10), 103)
        self.assertIsNone(arvore.buscar(20))
        arvore.fechar()

    def test_empresta_do_irmao_esquerdo(self):
        arquivo = ArquivoB(self.caminho, 3)
        filhos = [
            arquivo.criar_no(NoB(3, True, [1, 2], [101, 102])),
            arquivo.criar_no(NoB(3, True, [11], [111])),
            arquivo.criar_no(NoB(3, True, [16], [116])),
        ]
        raiz = arquivo.criar_no(
            NoB(3, False, [10, 15], [110, 115], filhos)
        )
        arquivo.set_raiz(raiz)
        arquivo.fechar()
        arvore = ArvoreB(self.caminho)
        esperados = {1: 101, 2: 102, 10: 110, 11: 111, 15: 115, 16: 116}

        self.remover_e_validar(arvore, esperados, 11)
        no_raiz = arvore._arquivo.ler_no(arvore.get_raiz())
        self.assertEqual(no_raiz.get_chaves(), (2, 15))
        self.assertEqual(
            arvore._arquivo.ler_no(no_raiz.get_filho(1)).get_chaves(), (10,)
        )
        arvore.fechar()

    def test_empresta_do_irmao_direito(self):
        arquivo = ArquivoB(self.caminho, 3)
        filhos = [
            arquivo.criar_no(NoB(3, True, [1], [101])),
            arquivo.criar_no(NoB(3, True, [11], [111])),
            arquivo.criar_no(NoB(3, True, [16, 17], [116, 117])),
        ]
        raiz = arquivo.criar_no(
            NoB(3, False, [10, 15], [110, 115], filhos)
        )
        arquivo.set_raiz(raiz)
        arquivo.fechar()
        arvore = ArvoreB(self.caminho)
        esperados = {1: 101, 10: 110, 11: 111, 15: 115, 16: 116, 17: 117}

        self.remover_e_validar(arvore, esperados, 11)
        no_raiz = arvore._arquivo.ler_no(arvore.get_raiz())
        self.assertEqual(no_raiz.get_chaves(), (10, 16))
        self.assertEqual(
            arvore._arquivo.ler_no(no_raiz.get_filho(1)).get_chaves(), (15,)
        )
        arvore.fechar()

    def test_redistribui_referencias_entre_nos_internos(self):
        arquivo = ArquivoB(self.caminho, 3)
        folhas_esquerda = [
            arquivo.criar_no(NoB(3, True, [5], [50])),
            arquivo.criar_no(NoB(3, True, [30], [300])),
        ]
        folha_direita_0 = arquivo.criar_no(NoB(3, True, [60], [600]))
        folha_direita_1 = arquivo.criar_no(NoB(3, True, [80], [800]))
        folha_direita_2 = arquivo.criar_no(NoB(3, True, [100], [1000]))
        filho_esquerdo = arquivo.criar_no(
            NoB(3, False, [20], [200], folhas_esquerda)
        )
        filho_direito = arquivo.criar_no(
            NoB(
                3,
                False,
                [70, 90],
                [700, 900],
                [folha_direita_0, folha_direita_1, folha_direita_2],
            )
        )
        raiz = arquivo.criar_no(
            NoB(3, False, [50], [500], [filho_esquerdo, filho_direito])
        )
        arquivo.set_raiz(raiz)
        arquivo.fechar()
        arvore = ArvoreB(self.caminho)
        esperados = {
            5: 50, 20: 200, 30: 300, 50: 500, 60: 600,
            70: 700, 80: 800, 90: 900, 100: 1000,
        }

        self.remover_e_validar(arvore, esperados, 5)
        novo_raiz = arvore._arquivo.ler_no(arvore.get_raiz())
        self.assertEqual(novo_raiz.get_chaves(), (70,))
        interno_esquerdo = arvore._arquivo.ler_no(novo_raiz.get_filho(0))
        interno_direito = arvore._arquivo.ler_no(novo_raiz.get_filho(1))
        self.assertEqual(interno_esquerdo.get_chaves(), (50,))
        self.assertEqual(interno_esquerdo.get_filhos()[1], folha_direita_0)
        self.assertEqual(interno_direito.get_chaves(), (90,))
        arvore.fechar()

    def test_funde_nos_internos_e_contrai_raiz(self):
        arquivo = ArquivoB(self.caminho, 3)
        folhas_esquerda = [
            arquivo.criar_no(NoB(3, True, [5], [50])),
            arquivo.criar_no(NoB(3, True, [30], [300])),
        ]
        folhas_direita = [
            arquivo.criar_no(NoB(3, True, [60], [600])),
            arquivo.criar_no(NoB(3, True, [80], [800])),
        ]
        interno_esquerdo = arquivo.criar_no(
            NoB(3, False, [20], [200], folhas_esquerda)
        )
        interno_direito = arquivo.criar_no(
            NoB(3, False, [70], [700], folhas_direita)
        )
        raiz_antiga = arquivo.criar_no(
            NoB(3, False, [50], [500], [interno_esquerdo, interno_direito])
        )
        arquivo.set_raiz(raiz_antiga)
        arquivo.fechar()
        arvore = ArvoreB(self.caminho)
        esperados = {5: 50, 20: 200, 30: 300, 50: 500, 60: 600, 70: 700, 80: 800}

        self.remover_e_validar(arvore, esperados, 5)
        raiz = arvore._arquivo.ler_no(arvore.get_raiz())
        self.assertEqual(raiz.get_chaves(), (50, 70))
        self.assertFalse(raiz.eh_folha())
        self.assertNotEqual(arvore.get_raiz(), raiz_antiga)
        arvore.fechar()

    def test_underflow_propaga_por_varios_niveis(self):
        arvore = self.criar_arvore(3, list(range(64)))
        esperados = {chave: chave * 10 + 3 for chave in range(64)}
        reducao_multinivel = False

        for chave in range(64):
            ativos_antes = arvore._arquivo.get_quantidade_nos()
            self.remover_e_validar(arvore, esperados, chave)
            ativos_depois = arvore._arquivo.get_quantidade_nos()
            if ativos_antes - ativos_depois > 1:
                reducao_multinivel = True
        self.assertTrue(reducao_multinivel)
        self.assertTrue(arvore.esta_vazia())
        arvore.fechar()

    def test_esvazia_arvore_reinsere_e_atualiza_chave_removida(self):
        arvore = self.criar_arvore(4, list(range(12)))
        esperados = {chave: chave * 10 + 3 for chave in range(12)}
        for chave in list(range(12)):
            self.remover_e_validar(arvore, esperados, chave)
        self.assertEqual(arvore.get_raiz(), REFERENCIA_AUSENTE)

        self.inserir_e_validar(arvore, esperados, 0, 900)
        self.assertEqual(arvore.buscar(0), 900)
        self.remover_e_validar(arvore, esperados, 0)
        self.inserir_e_validar(arvore, esperados, 0, -900)
        self.assertEqual(arvore.buscar(0), -900)
        arvore.fechar()

    def test_remove_negativos_zero_e_persiste_apos_reabrir(self):
        arvore = self.criar_arvore(5, [-10, -5, 0, 5, 10])
        esperados = {chave: chave * 10 + 3 for chave in (-10, -5, 0, 5, 10)}
        self.remover_e_validar(arvore, esperados, 0)
        self.remover_e_validar(arvore, esperados, -10)
        arvore.fechar()

        arvore = ArvoreB(self.caminho)
        validar_arvore(self, arvore, esperados)
        self.assertIsNone(arvore.buscar(0))
        self.assertIsNone(arvore.buscar(-10))
        for chave, registro in esperados.items():
            self.assertEqual(arvore.buscar(chave), registro)
        arvore.fechar()

    def test_ordens_3_a_7_com_remocoes_crescentes_e_decrescentes(self):
        for ordem in (3, 4, 5, 6, 7):
            for decrescente in (False, True):
                with self.subTest(ordem=ordem, decrescente=decrescente):
                    caminho = os.path.join(
                        self._temporario.name,
                        "d-{}-{}.bin".format(ordem, int(decrescente)),
                    )
                    arvore = ArvoreB(caminho, ordem)
                    esperados = {}
                    for chave in range(25):
                        arvore.inserir(chave, chave * 7 - 20)
                        esperados[chave] = chave * 7 - 20
                        validar_arvore(self, arvore, esperados)
                    sequencia = range(24, -1, -1) if decrescente else range(25)
                    for chave in sequencia:
                        self.remover_e_validar(arvore, esperados, chave)
                    arvore.fechar()

    def test_operacoes_misturadas_deterministicas_e_aleatorias(self):
        for ordem in (3, 5):
            with self.subTest(ordem=ordem):
                caminho = os.path.join(
                    self._temporario.name, "misturada-{}.bin".format(ordem)
                )
                arvore = ArvoreB(caminho, ordem)
                esperados = {}
                operacoes = [
                    ("I", 4, 40), ("I", 2, 20), ("B", 4, None),
                    ("R", 2, None), ("I", 2, 200), ("R", 99, None),
                    ("I", -1, 0), ("I", 4, -40), ("R", 4, None),
                ]
                gerador = random.Random(ordem)
                for _ in range(80):
                    chave = gerador.randrange(-15, 16)
                    tipo = gerador.choice(("I", "I", "R", "B"))
                    registro = gerador.randrange(-1000, 1001)
                    operacoes.append((tipo, chave, registro))

                for tipo, chave, registro in operacoes:
                    if tipo == "I":
                        arvore.inserir(chave, registro)
                        esperados[chave] = registro
                    elif tipo == "R":
                        resultado = arvore.remover(chave)
                        self.assertEqual(resultado, chave in esperados)
                        esperados.pop(chave, None)
                    else:
                        self.assertEqual(
                            arvore.buscar(chave), esperados.get(chave)
                        )

                    validar_arvore(self, arvore, esperados)
                    for chave_esperada, registro_esperado in esperados.items():
                        self.assertEqual(
                            arvore.buscar(chave_esperada), registro_esperado
                        )
                arvore.fechar()

    def test_casos_do_professor_com_operacoes_originais(self):
        for numero in range(1, 5):
            with self.subTest(caso=numero):
                caminho_entrada = os.path.join(
                    _DIRETORIO_PROJETO, "exemplos", "caso_teste_{}.txt".format(numero)
                )
                with open(caminho_entrada, "r", encoding="utf-8") as entrada:
                    linhas = [linha.strip() for linha in entrada if linha.strip()]
                ordem = int(linhas[0])
                quantidade = int(linhas[1])
                operacoes = linhas[2 : 2 + quantidade]
                caminho = os.path.join(
                    self._temporario.name, "caso-{}.bin".format(numero)
                )
                arvore = ArvoreB(caminho, ordem)
                esperados = {}
                resultados_busca = []

                for operacao in operacoes:
                    codigo = operacao[0]
                    argumentos = [
                        int(parte.strip())
                        for parte in operacao[1:].split(",")
                    ]
                    if codigo == "I":
                        chave, registro = argumentos
                        arvore.inserir(chave, registro)
                        esperados[chave] = registro
                    elif codigo == "R":
                        chave = argumentos[0]
                        resultado = arvore.remover(chave)
                        self.assertEqual(resultado, chave in esperados)
                        esperados.pop(chave, None)
                    elif codigo == "B":
                        chave = argumentos[0]
                        encontrado = arvore.buscar(chave)
                        self.assertEqual(chave in esperados, encontrado is not None)
                        if chave in esperados:
                            self.assertEqual(encontrado, esperados[chave])
                        resultados_busca.append((chave, encontrado))
                    validar_arvore(self, arvore, esperados)

                if numero == 1:
                    self.assertEqual(
                        resultados_busca,
                        [(15, None), (40, 40), (25, None), (78, None)],
                    )
                    self.assertEqual(
                        self.niveis(arvore),
                        [
                            [(51, 75)],
                            [(20, 40, 45), (55, 60, 62), (77,)],
                        ],
                    )
                arvore.fechar()

    @staticmethod
    def niveis(arvore):
        if arvore.esta_vazia():
            return []
        niveis = []
        atual = [arvore.get_raiz()]
        while atual:
            proximo = []
            chaves_nivel = []
            for identificador in atual:
                no = arvore._arquivo.ler_no(identificador)
                chaves_nivel.append(no.get_chaves())
                proximo.extend(no.get_filhos())
            niveis.append(chaves_nivel)
            atual = proximo
        return niveis

    def inserir_e_validar(self, arvore, esperados, chave, registro):
        arvore.inserir(chave, registro)
        esperados[chave] = registro
        validar_arvore(self, arvore, esperados)


if __name__ == "__main__":
    unittest.main()
