# Trabalho Pratico 1 - EDPAA - 2026/2
# Aluno: Fabio Cipriano Soave
# Matricula: 2025230364

import os
import tempfile
import unittest
from unittest.mock import patch

from arquivo_b import ArquivoB
from arvore_b import ArvoreB
from no_b import NoB, REFERENCIA_AUSENTE


class TesteArvoreB(unittest.TestCase):
    def setUp(self):
        self._temporario = tempfile.TemporaryDirectory()
        self.caminho = os.path.join(self._temporario.name, "arvore.bin")

    def tearDown(self):
        self._temporario.cleanup()

    @staticmethod
    def criar_no_folha(ordem, chaves, registros):
        return NoB(ordem, True, chaves, registros)

    def criar_arvore_folha(self, ordem=3):
        arquivo = ArquivoB(self.caminho, ordem)
        raiz = arquivo.criar_no(
            self.criar_no_folha(ordem, [7, 11], [700, 1100])
        )
        arquivo.set_raiz(raiz)
        arquivo.fechar()
        return raiz

    def criar_arvore_dois_niveis(self, ordem):
        arquivo = ArquivoB(self.caminho, ordem)
        filhos = [
            arquivo.criar_no(
                self.criar_no_folha(ordem, [5, 10], [50, 100])
            ),
            arquivo.criar_no(
                self.criar_no_folha(ordem, [25, 30], [0, 300])
            ),
            arquivo.criar_no(
                self.criar_no_folha(ordem, [50, 60], [500, 600])
            ),
        ]
        raiz = arquivo.criar_no(
            NoB(ordem, False, [20, 40], [2000, 4000], filhos)
        )
        arquivo.set_raiz(raiz)
        arquivo.fechar()
        return raiz, filhos

    def test_inicializa_arvore_vazia_sem_criar_arquivo(self):
        arvore = ArvoreB(self.caminho, 4)
        self.assertEqual(arvore.get_ordem(), 4)
        self.assertEqual(arvore.get_raiz(), REFERENCIA_AUSENTE)
        self.assertTrue(arvore.esta_vazia())
        self.assertIsNone(arvore.buscar(10))
        self.assertFalse(os.path.exists(self.caminho))
        arvore.fechar()

    def test_busca_chave_existente_na_raiz_folha(self):
        raiz = self.criar_arvore_folha()
        with ArvoreB(self.caminho) as arvore:
            self.assertEqual(arvore.get_raiz(), raiz)
            self.assertFalse(arvore.esta_vazia())
            self.assertEqual(arvore.buscar(11), 1100)

    def test_busca_chave_inexistente_em_folha(self):
        self.criar_arvore_folha()
        with ArvoreB(self.caminho) as arvore:
            self.assertIsNone(arvore.buscar(9))
            self.assertIsNone(arvore.buscar(15))

    def test_busca_em_arvore_de_dois_niveis_e_diferentes_filhos(self):
        self.criar_arvore_dois_niveis(3)
        with ArvoreB(self.caminho) as arvore:
            self.assertEqual(arvore.buscar(5), 50)
            self.assertEqual(arvore.buscar(25), 0)
            self.assertEqual(arvore.buscar(60), 600)
            self.assertIsNone(arvore.buscar(35))

    def test_busca_retorna_registro_de_chave_interna(self):
        self.criar_arvore_dois_niveis(4)
        with ArvoreB(self.caminho) as arvore:
            self.assertEqual(arvore.buscar(20), 2000)
            self.assertEqual(arvore.buscar(40), 4000)

    def test_registro_zero_nao_e_confundido_com_chave_ausente(self):
        self.criar_arvore_dois_niveis(3)
        with ArvoreB(self.caminho) as arvore:
            self.assertEqual(arvore.buscar(25), 0)
            self.assertIsNone(arvore.buscar(26))

    def test_busca_le_nos_do_arquivo_no_caminho_percorrido(self):
        raiz, filhos = self.criar_arvore_dois_niveis(3)
        with ArvoreB(self.caminho) as arvore:
            leitura_original = arvore._arquivo.ler_no
            with patch.object(
                arvore._arquivo, "ler_no", wraps=leitura_original
            ) as leitura:
                self.assertEqual(arvore.buscar(25), 0)
            self.assertEqual(
                [chamada.args[0] for chamada in leitura.call_args_list],
                [raiz, filhos[1]],
            )

    def test_busca_persistida_apos_fechar_e_reabrir(self):
        self.criar_arvore_dois_niveis(5)
        with ArvoreB(self.caminho) as arvore:
            self.assertEqual(arvore.buscar(30), 300)

    def test_busca_em_ordens_3_4_e_5(self):
        for ordem in (3, 4, 5):
            with self.subTest(ordem=ordem):
                caminho = os.path.join(
                    self._temporario.name, "ordem-{}.bin".format(ordem)
                )
                self.caminho = caminho
                self.criar_arvore_dois_niveis(ordem)
                with ArvoreB(caminho) as arvore:
                    self.assertEqual(arvore.get_ordem(), ordem)
                    self.assertEqual(arvore.buscar(5), 50)
                    self.assertEqual(arvore.buscar(20), 2000)
                    self.assertEqual(arvore.buscar(60), 600)
                    self.assertIsNone(arvore.buscar(35))

    def test_rejeita_chave_de_tipo_ou_faixa_invalida(self):
        arvore = ArvoreB(self.caminho, 3)
        with self.assertRaises(TypeError):
            arvore.buscar(True)
        with self.assertRaises(ValueError):
            arvore.buscar(1 << 63)
        arvore.fechar()

    def test_arvore_reaberta_recupera_raiz_e_ordem(self):
        raiz, _ = self.criar_arvore_dois_niveis(4)
        arvore = ArvoreB(self.caminho)
        self.assertEqual(arvore.get_ordem(), 4)
        self.assertEqual(arvore.get_raiz(), raiz)
        self.assertFalse(arvore.esta_vazia())
        arvore.fechar()


if __name__ == "__main__":
    unittest.main()
