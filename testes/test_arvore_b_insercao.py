# Trabalho Pratico 1 - EDPAA - 2026/2
# Aluno: Fabio Cipriano Soave
# Matricula: 2025230364

import os
import random
import tempfile
import unittest
from unittest.mock import patch

from arquivo_b import ArquivoB
from arvore_b import ArvoreB
from no_b import NoB, REFERENCIA_AUSENTE
from validacao_arvore import validar_arvore


_DIRETORIO_PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TesteInsercaoArvoreB(unittest.TestCase):
    def setUp(self):
        self._temporario = tempfile.TemporaryDirectory()
        self.caminho = os.path.join(self._temporario.name, "arvore.bin")

    def tearDown(self):
        self._temporario.cleanup()

    def validar_arvore(self, arvore, registros_esperados):
        validar_arvore(self, arvore, registros_esperados)

    def inserir_e_validar(self, arvore, registros_esperados, chave, registro):
        arvore.inserir(chave, registro)
        registros_esperados[chave] = registro
        self.validar_arvore(arvore, registros_esperados)

    def test_insere_na_arvore_vazia_e_sem_divisao(self):
        arvore = ArvoreB(self.caminho, 5)
        esperados = {}
        self.inserir_e_validar(arvore, esperados, 20, 2000)
        for chave, registro in ((10, 1000), (30, 0), (15, -15)):
            self.inserir_e_validar(arvore, esperados, chave, registro)
        self.assertEqual(arvore.buscar(30), 0)
        arvore.fechar()

    def test_insere_ordem_crescente_decrescente_e_aleatoria_nas_ordens_3_a_7(self):
        for ordem in (3, 4, 5, 6, 7):
            with self.subTest(ordem=ordem):
                sequencias = [
                    list(range(24)),
                    list(range(23, -1, -1)),
                ]
                aleatoria = list(range(24))
                random.Random(ordem).shuffle(aleatoria)
                sequencias.append(aleatoria)

                for numero, sequencia in enumerate(sequencias):
                    caminho = os.path.join(
                        self._temporario.name,
                        "ordem-{}-sequencia-{}.bin".format(ordem, numero),
                    )
                    arvore = ArvoreB(caminho, ordem)
                    esperados = {}
                    for chave in sequencia:
                        self.inserir_e_validar(
                            arvore, esperados, chave, chave * 13 - 7
                        )
                    for chave, registro in esperados.items():
                        self.assertEqual(arvore.buscar(chave), registro)
                    self.assertIsNone(arvore.buscar(1000))
                    arvore.fechar()

    def test_atualiza_chave_repetida_em_folha_e_no_interno(self):
        arvore = ArvoreB(self.caminho, 3)
        esperados = {}
        self.inserir_e_validar(arvore, esperados, 10, 100)
        self.inserir_e_validar(arvore, esperados, 5, 50)
        self.inserir_e_validar(arvore, esperados, 15, 150)
        self.inserir_e_validar(arvore, esperados, 5, 0)

        for chave in range(20, 0, -1):
            if chave not in esperados:
                self.inserir_e_validar(arvore, esperados, chave, chave * 10)

        raiz = arvore._arquivo.ler_no(arvore.get_raiz())
        self.assertFalse(raiz.eh_folha())
        chave_interna = raiz.get_chave(0)
        self.inserir_e_validar(arvore, esperados, chave_interna, -999)
        self.assertEqual(arvore.buscar(chave_interna), -999)
        arvore.fechar()

    def test_divide_raiz_e_preserva_registros_promovidos(self):
        arvore = ArvoreB(self.caminho, 4)
        esperados = {}
        for chave in (10, 20, 30, 40):
            self.inserir_e_validar(arvore, esperados, chave, chave * 100)

        raiz = arvore._arquivo.ler_no(arvore.get_raiz())
        self.assertFalse(raiz.eh_folha())
        self.assertEqual(raiz.get_chaves(), (20,))
        self.assertEqual(raiz.get_registros(), (2000,))
        self.assertEqual(len(raiz.get_filhos()), 2)
        arvore.fechar()

    def test_divisao_corresponde_ao_diagrama_dos_slides_ordem_cinco(self):
        arvore = ArvoreB(self.caminho, 5)
        esperados = {}
        for chave in (10, 20, 30, 40, 50):
            self.inserir_e_validar(
                arvore, esperados, chave, chave * 10
            )

        raiz = arvore._arquivo.ler_no(arvore.get_raiz())
        filho_esquerdo = arvore._arquivo.ler_no(raiz.get_filho(0))
        filho_direito = arvore._arquivo.ler_no(raiz.get_filho(1))
        self.assertEqual(raiz.get_chaves(), (30,))
        self.assertEqual(filho_esquerdo.get_chaves(), (10, 20))
        self.assertEqual(filho_direito.get_chaves(), (40, 50))
        arvore.fechar()

    def test_divide_folha_abaixo_da_raiz(self):
        arvore = ArvoreB(self.caminho, 3)
        esperados = {}
        for chave in (1, 2, 3, 0, -1):
            self.inserir_e_validar(arvore, esperados, chave, chave + 50)

        raiz = arvore._arquivo.ler_no(arvore.get_raiz())
        self.assertFalse(raiz.eh_folha())
        self.assertEqual(arvore._arquivo.get_quantidade_nos(), 4)
        arvore.fechar()

    def test_propaga_divisoes_de_nos_internos_em_varios_niveis(self):
        arvore = ArvoreB(self.caminho, 3)
        esperados = {}
        divisao_cascata_observada = False

        for chave in range(80):
            quantidade_antes = arvore._arquivo.get_proximo_id()
            with patch.object(
                arvore._arquivo,
                "criar_no",
                wraps=arvore._arquivo.criar_no,
            ):
                self.inserir_e_validar(
                    arvore, esperados, chave, chave * 2
                )
            novos_nos = arvore._arquivo.get_proximo_id() - quantidade_antes
            if novos_nos >= 3:
                divisao_cascata_observada = True

        self.assertTrue(divisao_cascata_observada)
        self.assertGreaterEqual(self.altura(arvore), 3)
        arvore.fechar()

    @staticmethod
    def altura(arvore):
        if arvore.esta_vazia():
            return 0

        def altura_no(identificador):
            no = arvore._arquivo.ler_no(identificador)
            if no.eh_folha():
                return 1
            return 1 + max(altura_no(filho) for filho in no.get_filhos())

        return altura_no(arvore.get_raiz())

    def test_chaves_negativas_zero_registros_distintos_e_persistencia(self):
        arvore = ArvoreB(self.caminho, 5)
        esperados = {}
        for chave, registro in ((0, 0), (-10, 999), (8, -8), (-3, 70), (12, 1)):
            self.inserir_e_validar(arvore, esperados, chave, registro)
        arvore.fechar()

        reaberta = ArvoreB(self.caminho)
        self.validar_arvore(reaberta, esperados)
        for chave, registro in esperados.items():
            self.assertEqual(reaberta.buscar(chave), registro)
        self.assertIsNone(reaberta.buscar(1))
        reaberta.fechar()

    def test_valida_argumentos_de_insercao(self):
        arvore = ArvoreB(self.caminho, 3)
        with self.assertRaises(TypeError):
            arvore.inserir(True, 1)
        with self.assertRaises(TypeError):
            arvore.inserir(1, False)
        with self.assertRaises(ValueError):
            arvore.inserir(1 << 63, 1)
        with self.assertRaises(ValueError):
            arvore.inserir(1, -(1 << 63) - 1)
        self.assertTrue(arvore.esta_vazia())
        arvore.fechar()

    def test_sequencias_de_insercao_dos_casos_do_professor(self):
        for numero in range(1, 5):
            caminho_entrada = os.path.join(
                _DIRETORIO_PROJETO, "exemplos", "caso_teste_{}.txt".format(numero)            )
            with open(caminho_entrada, "r", encoding="utf-8") as entrada:
                linhas = [linha.strip() for linha in entrada if linha.strip()]
            ordem = int(linhas[0])
            quantidade_operacoes = int(linhas[1])
            operacoes = linhas[2 : 2 + quantidade_operacoes]
            self.assertEqual(len(operacoes), quantidade_operacoes)

            caminho = os.path.join(
                self._temporario.name, "caso-professor-{}.bin".format(numero)
            )
            arvore = ArvoreB(caminho, ordem)
            esperados = {}
            for operacao in operacoes:
                if not operacao.startswith("I"):
                    continue
                chave, registro = (
                    parte.strip()
                    for parte in operacao[1:].split(",", 1)
                )
                self.inserir_e_validar(
                    arvore, esperados, int(chave), int(registro)
                )
            arvore.fechar()

            reaberta = ArvoreB(caminho)
            self.validar_arvore(reaberta, esperados)
            for chave, registro in esperados.items():
                self.assertEqual(reaberta.buscar(chave), registro)
            reaberta.fechar()


if __name__ == "__main__":
    unittest.main()
