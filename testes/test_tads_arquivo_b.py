# Trabalho Pratico 1 - EDPAA - 2026/2
# Aluno: Fabio Cipriano Soave
# Matricula: 2025230364

import os
import struct
import tempfile
import unittest

from arquivo_b import ArquivoB
from no_b import NoB, REFERENCIA_AUSENTE


class TesteNoB(unittest.TestCase):
    def test_cria_no_folha(self):
        no = NoB(3, True)
        self.assertTrue(no.eh_folha())
        self.assertEqual(no.get_numero_chaves(), 0)
        self.assertEqual(no.get_filhos(), ())

    def test_cria_no_interno(self):
        no = NoB(4, False, [20, 40], [200, 400], [0, 1, 2])
        self.assertFalse(no.eh_folha())
        self.assertEqual(no.get_filhos(), (0, 1, 2))

    def test_chaves_e_registros_associados(self):
        no = NoB(5, True, [10, 30], [100, 300])
        self.assertEqual(no.get_chaves(), (10, 30))
        self.assertEqual(no.get_registros(), (100, 300))
        self.assertEqual(no.get_registro(1), 300)

    def test_limite_fisico_de_chaves(self):
        no = NoB(3, True, [1, 2], [11, 22])
        with self.assertRaises(ValueError):
            no.definir_chaves_registros(
                [1, 2, 3, 4], [11, 22, 33, 44]
            )

    def test_converte_para_bytes_e_reconstroi(self):
        original = NoB(4, False, [-20, 50], [1000, -2000], [0, 1, 2])
        dados = original.para_bytes()
        reconstruido = NoB.de_bytes(dados, 4)
        self.assertEqual(reconstruido.get_chaves(), (-20, 50))
        self.assertEqual(reconstruido.get_registros(), (1000, -2000))
        self.assertEqual(reconstruido.get_filhos(), (0, 1, 2))
        self.assertFalse(reconstruido.eh_folha())

    def test_tamanho_fixo_para_mesma_ordem(self):
        vazio = NoB(5, True)
        cheio = NoB(5, True, [1, 2, 3, 4], [11, 22, 33, 44])
        self.assertEqual(len(vazio.para_bytes()), len(cheio.para_bytes()))
        self.assertEqual(len(cheio.para_bytes()), NoB.tamanho_em_bytes(5))

    def test_rejeita_dados_binarios_inconsistentes(self):
        dados = bytearray(NoB(3, True).para_bytes())
        struct.pack_into("<I", dados, 0, 3)
        with self.assertRaises(ValueError):
            NoB.de_bytes(bytes(dados), 3)

        with self.assertRaises(ValueError):
            NoB.de_bytes(b"curto", 3)

    def test_rejeita_formato_de_nos_invalido(self):
        with self.assertRaises(ValueError):
            NoB(3, True, [2, 1], [20, 10])
        with self.assertRaises(ValueError):
            NoB(3, False, [1], [10], [0])

    def test_altera_chaves_e_filhos_atomicamente(self):
        no = NoB(4, False, [20, 40], [200, 400], [0, 1, 2])
        no.definir_conteudo(
            [10, 20, 40], [100, 200, 400], [3, 0, 1, 2]
        )
        self.assertEqual(no.get_chaves(), (10, 20, 40))
        self.assertEqual(no.get_filhos(), (3, 0, 1, 2))
        self.assertEqual(len(no.para_bytes()), NoB.tamanho_em_bytes(4))

    def test_atualizacao_atomica_invalida_preserva_conteudo(self):
        no = NoB(4, False, [20], [200], [0, 1])
        with self.assertRaises(ValueError):
            no.definir_conteudo([10, 20], [100, 200], [2, 3])
        self.assertEqual(no.get_chaves(), (20,))
        self.assertEqual(no.get_filhos(), (0, 1))

    def test_aceita_overflow_temporario_em_memoria(self):
        no = NoB(3, False, [1, 2, 3], [10, 20, 30], [0, 1, 2, 3])
        self.assertEqual(no.get_numero_chaves(), 3)
        self.assertEqual(no.get_filhos(), (0, 1, 2, 3))
        with self.assertRaises(ValueError):
            no.para_bytes()


class TesteArquivoB(unittest.TestCase):
    def setUp(self):
        self._temporario = tempfile.TemporaryDirectory()
        self.caminho = os.path.join(self._temporario.name, "nos.bin")

    def tearDown(self):
        self._temporario.cleanup()

    @staticmethod
    def no_folha(ordem, chave):
        return NoB(ordem, True, [chave], [chave * 10])

    def test_cria_arquivo_e_armazena_nos_em_ordens_3_4_5(self):
        for ordem in (3, 4, 5):
            with self.subTest(ordem=ordem):
                caminho = os.path.join(self._temporario.name, "ordem-{}.bin".format(ordem))
                arquivo = ArquivoB(caminho, ordem)
                self.assertFalse(os.path.exists(caminho))
                ids = [
                    arquivo.criar_no(self.no_folha(ordem, chave))
                    for chave in (10, 20, 30)
                ]
                self.assertEqual(ids, [0, 1, 2])
                self.assertTrue(os.path.isfile(caminho))
                self.assertEqual(
                    [arquivo.ler_no(i).get_chaves() for i in ids],
                    [(10,), (20,), (30,)],
                )
                arquivo.fechar()
                reaberto = ArquivoB(caminho)
                self.assertEqual(reaberto.get_ordem(), ordem)
                self.assertEqual(reaberto.get_quantidade_nos(), 3)
                self.assertEqual(
                    [reaberto.ler_no(i).get_chaves() for i in ids],
                    [(10,), (20,), (30,)],
                )
                reaberto.fechar()

    def test_atualiza_um_no_sem_alterar_os_demais(self):
        arquivo = ArquivoB(self.caminho, 4)
        ids = [arquivo.criar_no(self.no_folha(4, chave)) for chave in (1, 2, 3)]
        arquivo.atualizar_no(ids[1], NoB(4, True, [22], [220]))
        self.assertEqual(arquivo.ler_no(ids[0]).get_chaves(), (1,))
        self.assertEqual(arquivo.ler_no(ids[1]).get_registros(), (220,))
        self.assertEqual(arquivo.ler_no(ids[2]).get_chaves(), (3,))
        arquivo.fechar()

    def test_offsets_sao_corretos(self):
        with ArquivoB(self.caminho, 3) as arquivo:
            arquivo.criar_no(self.no_folha(3, 1))
            arquivo.criar_no(self.no_folha(3, 2))
            tamanho_cabecalho = struct.calcsize("<8sHQQQq")
            tamanho_no = struct.calcsize("<IB") + 8 * (3 * 3 - 2)
            self.assertEqual(arquivo.tamanho_cabecalho(), tamanho_cabecalho)
            self.assertEqual(arquivo.tamanho_no(), tamanho_no)
            self.assertEqual(arquivo.tamanho_posicao(), tamanho_no + 1)
            self.assertEqual(arquivo.offset_no(0), tamanho_cabecalho)
            self.assertEqual(
                arquivo.offset_no(1), tamanho_cabecalho + tamanho_no + 1
            )

    def test_reabre_recupera_nos_metadados_e_raiz(self):
        arquivo = ArquivoB(self.caminho, 5)
        ids = [arquivo.criar_no(self.no_folha(5, chave)) for chave in (12, 24)]
        arquivo.set_raiz(ids[1])
        arquivo.fechar()

        reaberto = ArquivoB(self.caminho)
        self.assertEqual(reaberto.get_ordem(), 5)
        self.assertEqual(reaberto.get_quantidade_nos(), 2)
        self.assertEqual(reaberto.get_quantidade_posicoes_alocadas(), 2)
        self.assertEqual(reaberto.get_proximo_id(), 2)
        self.assertEqual(reaberto.get_raiz(), 1)
        self.assertEqual(reaberto.ler_no(0).get_chaves(), (12,))
        self.assertEqual(reaberto.ler_no(1).get_registros(), (240,))
        reaberto.fechar()

    def test_referencias_invalidas_sao_rejeitadas(self):
        arquivo = ArquivoB(self.caminho, 3)
        arquivo.criar_no(self.no_folha(3, 1))
        with self.assertRaises(IndexError):
            arquivo.ler_no(1)
        with self.assertRaises(ValueError):
            arquivo.ler_no(-1)
        with self.assertRaises(IndexError):
            arquivo.set_raiz(1)
        with self.assertRaises(IndexError):
            arquivo.criar_no(NoB(3, False, [2], [20], [0, 5]))
        arquivo.fechar()

    def test_rejeita_arquivo_incompleto_e_ordem_incompativel(self):
        with open(self.caminho, "wb") as arquivo:
            arquivo.write(b"curto")
        with self.assertRaises(ValueError):
            ArquivoB(self.caminho)

        os.remove(self.caminho)
        arquivo = ArquivoB(self.caminho, 3)
        arquivo.criar_no(self.no_folha(3, 1))
        arquivo.fechar()
        with open(self.caminho, "r+b") as arquivo_binario:
            arquivo_binario.truncate(os.path.getsize(self.caminho) - 1)
        with self.assertRaises(ValueError):
            ArquivoB(self.caminho)

        os.remove(self.caminho)
        arquivo = ArquivoB(self.caminho, 3)
        arquivo.criar_no(self.no_folha(3, 1))
        arquivo.fechar()
        with self.assertRaises(ValueError):
            ArquivoB(self.caminho, 4)

    def test_rejeita_no_binario_corrompido_ao_ler(self):
        arquivo = ArquivoB(self.caminho, 3)
        arquivo.criar_no(self.no_folha(3, 1))
        arquivo.fechar()
        offset_quantidade = struct.calcsize("<8sHQQQq") + 1
        with open(self.caminho, "r+b") as arquivo_binario:
            arquivo_binario.seek(offset_quantidade)
            arquivo_binario.write(struct.pack("<I", 3))
        with ArquivoB(self.caminho) as corrompido:
            with self.assertRaises(ValueError):
                corrompido.ler_no(0)

    def test_raiz_pode_ser_esvaziada(self):
        arquivo = ArquivoB(self.caminho, 3)
        identificador = arquivo.criar_no(self.no_folha(3, 7))
        arquivo.set_raiz(identificador)
        arquivo.set_raiz(REFERENCIA_AUSENTE)
        arquivo.fechar()
        reaberto = ArquivoB(self.caminho)
        self.assertEqual(reaberto.get_raiz(), REFERENCIA_AUSENTE)
        reaberto.fechar()

    def test_armazenamento_inicializado_pode_nao_ter_arquivo(self):
        arquivo = ArquivoB(self.caminho, 3)
        self.assertFalse(os.path.exists(self.caminho))
        with arquivo as armazenamento:
            self.assertEqual(armazenamento.get_ordem(), 3)
            self.assertEqual(armazenamento.get_proximo_id(), 0)
            self.assertEqual(armazenamento.get_quantidade_posicoes_alocadas(), 0)
            self.assertEqual(armazenamento.get_quantidade_nos(), 0)
            self.assertFalse(os.path.exists(self.caminho))
        self.assertFalse(os.path.exists(self.caminho))

    def test_objeto_fechado_rejeita_novas_operacoes(self):
        arquivo = ArquivoB(self.caminho, 3)
        arquivo.criar_no(self.no_folha(3, 5))
        arquivo.fechar()

        with self.assertRaises(ValueError):
            with arquivo:
                pass
        with self.assertRaises(ValueError):
            arquivo.get_quantidade_nos()
        with self.assertRaises(ValueError):
            arquivo.criar_no(self.no_folha(3, 6))

        reaberto = ArquivoB(self.caminho)
        self.assertEqual(reaberto.ler_no(0).get_chaves(), (5,))
        reaberto.fechar()

    def test_contabiliza_nos_ativos_sem_reutilizar_posicoes(self):
        arquivo = ArquivoB(self.caminho, 4)
        ids = [
            arquivo.criar_no(self.no_folha(4, chave))
            for chave in (1, 2, 3)
        ]
        arquivo.set_raiz(ids[0])
        with self.assertRaises(ValueError):
            arquivo.desativar_no(ids[0])

        arquivo.set_raiz(ids[2])
        arquivo.desativar_no(ids[0])
        self.assertEqual(arquivo.get_quantidade_nos(), 2)
        self.assertEqual(arquivo.get_quantidade_posicoes_alocadas(), 3)
        self.assertEqual(arquivo.get_proximo_id(), 3)
        with self.assertRaises(ValueError):
            arquivo.ler_no(ids[0])

        novo_id = arquivo.criar_no(self.no_folha(4, 4))
        self.assertEqual(novo_id, 3)
        arquivo.fechar()

        reaberto = ArquivoB(self.caminho)
        self.assertEqual(reaberto.get_quantidade_nos(), 3)
        self.assertEqual(reaberto.get_quantidade_posicoes_alocadas(), 4)
        self.assertEqual(reaberto.get_proximo_id(), 4)
        self.assertEqual(reaberto.get_raiz(), ids[2])
        with self.assertRaises(ValueError):
            reaberto.ler_no(ids[0])
        self.assertEqual(reaberto.ler_no(novo_id).get_chaves(), (4,))
        reaberto.fechar()

    def test_rejeita_contador_de_nos_ativos_inconsistente(self):
        arquivo = ArquivoB(self.caminho, 3)
        arquivo.criar_no(self.no_folha(3, 7))
        arquivo.fechar()

        with open(self.caminho, "r+b") as arquivo_binario:
            arquivo_binario.seek(struct.calcsize("<8sHQ") + struct.calcsize("<Q"))
            arquivo_binario.write(struct.pack("<Q", 0))
        with self.assertRaises(ValueError):
            ArquivoB(self.caminho)


if __name__ == "__main__":
    unittest.main()
