# Trabalho Pratico 1 - EDPAA - 2026/2
# Aluno: Fabio Cipriano Soave
# Matricula: 2025230364

import os
import subprocess
import sys
import tempfile
import unittest

from arvore_b import ArvoreB
from trab1 import _formatar_saida


_DIRETORIO_PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SCRIPT = os.path.join(_DIRETORIO_PROJETO, "trab1.py")
_REFERENCIA_CASO_1 = (
    "O REGISTRO NAO ESTA NA ARVORE!\n"
    "O REGISTRO ESTA NA ARVORE!\n"
    "O REGISTRO NAO ESTA NA ARVORE!\n"
    "O REGISTRO NAO ESTA NA ARVORE!\n"
    "\n"
    "-- ARVORE B\n"
    "[key: 51, key: 75, ]\n"
    "[key: 20, key: 40, key: 45, ]"
    "[key: 55, key: 60, key: 62, ]"
    "[key: 77, ]\n"
)


class TestePercursoLargura(unittest.TestCase):
    def setUp(self):
        self._temporario = tempfile.TemporaryDirectory()

    def tearDown(self):
        self._temporario.cleanup()

    def test_percurso_de_arvore_vazia(self):
        caminho = os.path.join(self._temporario.name, "vazia.bin")
        with ArvoreB(caminho, 3) as arvore:
            self.assertEqual(arvore.percorrer_em_largura(), ())
            self.assertEqual(_formatar_saida([], ()), "-- ARVORE B\n")

    def test_percurso_de_um_dois_e_varios_niveis(self):
        for ordem, quantidade, niveis_esperados in (
            (3, 1, 1),
            (3, 5, 2),
            (3, 20, 4),
        ):
            caminho = os.path.join(
                self._temporario.name,
                "ordem-{}-chaves-{}.bin".format(ordem, quantidade),
            )
            with ArvoreB(caminho, ordem) as arvore:
                for chave in range(quantidade):
                    arvore.inserir(chave, chave * 10)
                niveis = arvore.percorrer_em_largura()
                self.assertEqual(len(niveis), niveis_esperados)
                self.assertTrue(all(isinstance(nivel, tuple) for nivel in niveis))
                self.assertTrue(
                    all(isinstance(chaves_no, tuple) for nivel in niveis for chaves_no in nivel)
                )
                self.assertEqual(
                    sorted(chave for nivel in niveis for no in nivel for chave in no),
                    list(range(quantidade)),
                )
                if quantidade == 20:
                    self.assertGreaterEqual(len(niveis), 3)

    def test_saida_concatenada_pontuacao_e_espacos(self):
        saida = _formatar_saida(
            ["O REGISTRO ESTA NA ARVORE!"],
            (((20, 40),), ((1,), (30,), (50,))),
        )
        self.assertEqual(
            saida,
            "O REGISTRO ESTA NA ARVORE!\n\n"
            "-- ARVORE B\n"
            "[key: 20, key: 40, ]\n"
            "[key: 1, ][key: 30, ][key: 50, ]\n",
        )


class TesteIntegracaoTrab1(unittest.TestCase):
    def setUp(self):
        self._temporario = tempfile.TemporaryDirectory()
        self.raiz = self._temporario.name
        self.entrada_dir = os.path.join(self.raiz, "entradas")
        self.saida_dir = os.path.join(self.raiz, "resultados")
        os.makedirs(self.entrada_dir)
        os.makedirs(self.saida_dir)

    def tearDown(self):
        self._temporario.cleanup()

    def executar(self, conteudo, nome="entrada.txt"):
        caminho_entrada = os.path.join(self.entrada_dir, nome)
        caminho_saida = os.path.join(self.saida_dir, "saida.txt")
        with open(caminho_entrada, "w", encoding="utf-8", newline="\n") as arquivo:
            arquivo.write(conteudo)
        processo = subprocess.run(
            [sys.executable, _SCRIPT, os.path.relpath(caminho_entrada, self.raiz),
             os.path.relpath(caminho_saida, self.raiz)],
            cwd=self.raiz,
            capture_output=True,
            text=True,
            check=False,
        )
        return processo, caminho_entrada, caminho_saida

    def test_argumentos_entrada_operacoes_buscas_e_saida_exata(self):
        entrada = (
            "3\n"
            "8\n"
            "I 2, 0\n"
            "I 1, 10\n"
            "I 2, 20\n"
            "B 2\n"
            "R 1\n"
            "B 1\n"
            "R 99\n"
            "B 2\n"
        )
        processo, _, caminho_saida = self.executar(entrada)
        self.assertEqual(processo.returncode, 0, processo.stderr)
        self.assertEqual(processo.stdout, "")
        self.assertEqual(processo.stderr, "")
        with open(caminho_saida, "rb") as arquivo:
            self.assertEqual(
                arquivo.read(),
                (
                    "O REGISTRO ESTA NA ARVORE!\n"
                    "O REGISTRO NAO ESTA NA ARVORE!\n"
                    "O REGISTRO ESTA NA ARVORE!\n"
                    "\n-- ARVORE B\n"
                    "[key: 2, ]\n"
                ).encode("utf-8"),
            )

    def test_arquivo_binario_persistente_e_reinicializado_em_reexecucao(self):
        processo, _, caminho_saida = self.executar(
            "3\n2\nI 1, 11\nB 1\n"
        )
        self.assertEqual(processo.returncode, 0, processo.stderr)
        caminho_binario = caminho_saida + ".arvore_b.bin"
        self.assertTrue(os.path.isfile(caminho_binario))
        self.assertGreater(os.path.getsize(caminho_binario), 0)

        processo, _, _ = self.executar("3\n1\nB 1\n")
        self.assertEqual(processo.returncode, 0, processo.stderr)
        self.assertEqual(processo.stdout, "")
        self.assertFalse(os.path.exists(caminho_binario))
        with open(caminho_saida, "rb") as arquivo:
            self.assertEqual(
                arquivo.read(),
                (
                    "O REGISTRO NAO ESTA NA ARVORE!\n"
                    "\n-- ARVORE B\n"
                ).encode("utf-8"),
            )

    def test_sem_insercoes_gera_saida_sem_criar_binario(self):
        caminho_binario = os.path.join(
            self.saida_dir, "saida.txt.arvore_b.bin"
        )
        processo, _, caminho_saida = self.executar("3\n0\n")
        self.assertEqual(processo.returncode, 0, processo.stderr)
        self.assertEqual(processo.stdout, "")
        self.assertEqual(processo.stderr, "")
        with open(caminho_saida, "rb") as arquivo:
            self.assertEqual(arquivo.read(), b"-- ARVORE B\n")
        self.assertFalse(os.path.exists(caminho_binario))

        processo, _, caminho_saida = self.executar("3\n2\nB 1\nB 0\n")
        self.assertEqual(processo.returncode, 0, processo.stderr)
        self.assertEqual(processo.stdout, "")
        self.assertEqual(processo.stderr, "")
        with open(caminho_saida, "rb") as arquivo:
            self.assertEqual(
                arquivo.read(),
                (
                    "O REGISTRO NAO ESTA NA ARVORE!\n"
                    "O REGISTRO NAO ESTA NA ARVORE!\n"
                    "\n-- ARVORE B\n"
                ).encode("utf-8"),
            )
        self.assertFalse(os.path.exists(caminho_binario))

    def test_ordens_3_4_5_e_caminhos_relativos(self):
        for ordem in (3, 4, 5):
            with self.subTest(ordem=ordem):
                processo, _, caminho_saida = self.executar(
                    "{}\n5\nI -1, 7\nI 0, 0\nB 0\nR -1\nB -1\n".format(ordem),
                    "ordem-{}.txt".format(ordem),
                )
                self.assertEqual(processo.returncode, 0, processo.stderr)
                self.assertEqual(processo.stdout, "")
                self.assertTrue(os.path.isfile(caminho_saida))
                self.assertTrue(
                    os.path.isfile(caminho_saida + ".arvore_b.bin")
                )

    def test_mensagem_de_uso_em_quantidade_incorreta_de_argumentos(self):
        processo = subprocess.run(
            [sys.executable, _SCRIPT],
            cwd=self.raiz,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(processo.returncode, 0)
        self.assertEqual(processo.stdout, "")

    def test_caso_1_corresponde_exatamente_ao_exemplo_oficial(self):
        caminho_entrada = os.path.join(
            _DIRETORIO_PROJETO, "exemplos", "caso_teste_1.txt"
        )
        caminho_saida = os.path.join(self.saida_dir, "caso-1-saida.txt")
        processo = subprocess.run(
            [sys.executable, _SCRIPT, caminho_entrada, caminho_saida],
            cwd=self.raiz,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(processo.returncode, 0, processo.stderr)
        self.assertEqual(processo.stdout, "")
        self.assertEqual(processo.stderr, "")
        with open(caminho_saida, "rb") as arquivo:
            self.assertEqual(arquivo.read(), _REFERENCIA_CASO_1.encode("utf-8"))
        self.assertTrue(
            os.path.isfile(caminho_saida + ".arvore_b.bin")
        )

    def test_casos_2_3_4_processam_sem_gabarito_inventado(self):
        for numero in (2, 3, 4):
            with self.subTest(caso=numero):
                caminho_entrada = os.path.join(
                    _DIRETORIO_PROJETO, "exemplos", "caso_teste_{}.txt".format(numero)
                )
                caminho_saida = os.path.join(
                    self.saida_dir, "caso-{}-saida.txt".format(numero)
                )
                processo = subprocess.run(
                    [sys.executable, _SCRIPT, caminho_entrada, caminho_saida],
                    cwd=self.raiz,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(processo.returncode, 0, processo.stderr)
                self.assertEqual(processo.stdout, "")
                self.assertEqual(processo.stderr, "")
                self.assertTrue(os.path.isfile(caminho_saida))
                self.assertTrue(
                    os.path.isfile(caminho_saida + ".arvore_b.bin")
                )
                with open(caminho_saida, "r", encoding="utf-8") as arquivo:
                    conteudo = arquivo.read()
                self.assertTrue(
                    conteudo.startswith("-- ARVORE B\n")
                    or "\n-- ARVORE B\n" in conteudo
                )


if __name__ == "__main__":
    unittest.main()
