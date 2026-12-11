# Trabalho Pratico 1 - EDPAA - 2026/2
# Aluno: Fabio Cipriano Soave
# Matricula: 2025230364

"""TAD para armazenamento de nós de Árvore B em arquivo binário."""

from __future__ import annotations

import os
import struct
from typing import Optional, Union

from no_b import NoB, REFERENCIA_AUSENTE


_MAGICA = b"EDPAAB02"
_VERSAO = 2
# Metadados persistentes: assinatura, versao, ordem, proximo ID, nos ativos e raiz.
_FORMATO_CABECALHO = "<8sHQQQq"
_TAMANHO_CABECALHO = struct.calcsize(_FORMATO_CABECALHO)
# Cada posicao tem um byte de estado seguido pela representacao fixa de um NoB.
_FORMATO_ESTADO_NO = "<B"
_TAMANHO_ESTADO_NO = struct.calcsize(_FORMATO_ESTADO_NO)
_NO_INATIVO = 0
_NO_ATIVO = 1
_TIPO_CAMINHO = Union[str, bytes, os.PathLike]


class ArquivoB:
    """Armazena nós por ID sequencial; os IDs não mudam quando nós são atualizados."""

    def __init__(self, caminho: _TIPO_CAMINHO, ordem: Optional[int] = None) -> None:
        # A arvore vazia guarda metadados em memoria; o arquivo nasce no primeiro no.
        self._caminho = os.fspath(caminho)
        self._arquivo = None
        self._ordem: Optional[int] = None
        self._proximo_id = 0
        self._quantidade_nos_ativos = 0
        self._raiz = REFERENCIA_AUSENTE
        self._fechado = False

        if os.path.exists(self._caminho):
            self._abrir_existente(ordem)
        elif ordem is not None:
            NoB.capacidade_chaves(ordem)
            self._ordem = ordem
        else:
            raise ValueError("A ordem é necessária para criar um arquivo novo.")

    def _abrir_existente(self, ordem: Optional[int]) -> None:
        # Recupera do cabecalho a ordem e o estado para continuar usando os mesmos IDs.
        self._arquivo = open(self._caminho, "r+b")
        try:
            # seek posiciona a leitura no inicio; struct reconstrui os metadados.
            self._arquivo.seek(0)
            dados = self._arquivo.read(_TAMANHO_CABECALHO)
            if len(dados) != _TAMANHO_CABECALHO:
                raise ValueError("Arquivo incompleto: cabeçalho ausente ou truncado.")

            (
                magica,
                versao,
                ordem_salva,
                proximo_id,
                quantidade_nos_ativos,
                raiz,
            ) = struct.unpack(_FORMATO_CABECALHO, dados)
            if magica != _MAGICA or versao != _VERSAO:
                raise ValueError("Cabeçalho binário inválido ou versão não suportada.")
            NoB.capacidade_chaves(ordem_salva)
            if ordem is not None and ordem != ordem_salva:
                raise ValueError("A ordem informada não corresponde ao arquivo.")

            self._ordem = ordem_salva
            self._proximo_id = proximo_id
            self._quantidade_nos_ativos = quantidade_nos_ativos
            self._raiz = raiz
            self._validar_metadados()

            # O tamanho deve corresponder ao cabecalho mais todas as posicoes alocadas.
            tamanho_esperado = (
                _TAMANHO_CABECALHO
                + self._proximo_id * self._tamanho_posicao()
            )
            self._arquivo.seek(0, os.SEEK_END)
            if self._arquivo.tell() != tamanho_esperado:
                raise ValueError("Arquivo incompleto ou com dados excedentes.")
            ativos_no_arquivo = 0
            for identificador in range(self._proximo_id):
                estado = self._ler_estado_no(identificador)
                if estado == _NO_ATIVO:
                    ativos_no_arquivo += 1
            if ativos_no_arquivo != self._quantidade_nos_ativos:
                raise ValueError("Quantidade de nós ativos inconsistente.")
            # A raiz salva deve apontar para uma posicao existente e ativa.
            if (
                self._raiz != REFERENCIA_AUSENTE
                and self._ler_estado_no(self._raiz) != _NO_ATIVO
            ):
                raise ValueError("A raiz aponta para um nó inativo.")
        except Exception:
            self._arquivo.close()
            self._arquivo = None
            self._fechado = True
            raise

    def get_ordem(self) -> int:
        self._garantir_aberto()
        return self._ordem

    def get_quantidade_nos(self) -> int:
        self._garantir_aberto()
        return self._quantidade_nos_ativos

    def get_proximo_id(self) -> int:
        self._garantir_aberto()
        return self._proximo_id

    def get_quantidade_posicoes_alocadas(self) -> int:
        self._garantir_aberto()
        return self._proximo_id

    def tamanho_no(self) -> int:
        self._garantir_aberto()
        return NoB.tamanho_em_bytes(self._ordem)

    def tamanho_cabecalho(self) -> int:
        self._garantir_aberto()
        return _TAMANHO_CABECALHO

    def tamanho_posicao(self) -> int:
        self._garantir_aberto()
        return self._tamanho_posicao()

    def offset_no(self, identificador: int) -> int:
        """Calcula a posicao fisica do no a partir do seu ID sequencial."""
        self._garantir_aberto()
        self._validar_id(identificador)
        if identificador >= self._proximo_id:
            raise IndexError("Identificador de nó inexistente.")
        # Como todas as posicoes tem o mesmo tamanho, cada ID tem offset direto.
        return _TAMANHO_CABECALHO + identificador * self._tamanho_posicao()

    def criar_no(self, no: NoB) -> int:
        # IDs crescem em sequencia; posicoes desativadas nao sao reutilizadas.
        self._validar_no(no)
        identificador = self._proximo_id
        self._validar_referencias(no)
        dados = no.para_bytes()
        if self._arquivo is None:
            # O arquivo e criado somente na primeira gravacao de um no.
            # Essa escolha evita gerar um binario para uma arvore que permanece vazia.
            self._criar_arquivo()
        offset = self.offset_novo_no(identificador)
        # seek seleciona a posicao; estado e conteudo ocupam um registro fixo.
        self._arquivo.seek(offset)
        estado_escrito = self._arquivo.write(
            struct.pack(_FORMATO_ESTADO_NO, _NO_ATIVO)
        )
        bytes_escritos = self._arquivo.write(dados)
        if estado_escrito != _TAMANHO_ESTADO_NO or bytes_escritos != len(dados):
            raise OSError("Não foi possível gravar o nó inteiro.")
        self._proximo_id += 1
        self._quantidade_nos_ativos += 1
        self._gravar_cabecalho()
        # flush envia as alteracoes pendentes do buffer para o arquivo.
        self._arquivo.flush()
        return identificador

    def offset_novo_no(self, identificador: int) -> int:
        """Calcula o offset fixo da proxima posicao usando seu ID sequencial."""
        self._garantir_aberto()
        self._validar_id(identificador)
        if identificador != self._proximo_id:
            raise ValueError("O novo nó deve usar o próximo identificador disponível.")
        return _TAMANHO_CABECALHO + identificador * self._tamanho_posicao()

    def ler_no(self, identificador: int) -> NoB:
        """Carrega sob demanda um no ativo do arquivo binario."""
        self._garantir_aberto()
        offset = self.offset_no(identificador)
        if self._ler_estado_no(identificador) != _NO_ATIVO:
            raise ValueError("O nó está inativo.")
        # seek seleciona a posicao do no e read obtem apenas seus bytes serializados.
        self._arquivo.seek(offset + _TAMANHO_ESTADO_NO)
        dados = self._arquivo.read(self.tamanho_no())
        if len(dados) != self.tamanho_no():
            raise ValueError("Registro de nó incompleto ou truncado.")
        no = NoB.de_bytes(dados, self._ordem)
        self._validar_referencias(no)
        return no

    def atualizar_no(self, identificador: int, no: NoB) -> None:
        """Atualiza o conteudo no mesmo offset, sem trocar o ID do no."""
        self._validar_no(no)
        offset = self.offset_no(identificador)
        if self._ler_estado_no(identificador) != _NO_ATIVO:
            raise ValueError("Não é possível atualizar um nó inativo.")
        self._validar_referencias(no)
        dados = no.para_bytes()
        self._arquivo.seek(offset + _TAMANHO_ESTADO_NO)
        escritos = self._arquivo.write(dados)
        if escritos != len(dados):
            raise OSError("Não foi possível atualizar o nó inteiro.")
        self._arquivo.flush()

    def desativar_no(self, identificador: int) -> None:
        """Marca a posição como inativa sem reutilizar seu ID ou offset."""
        self._garantir_aberto()
        offset = self.offset_no(identificador)
        if identificador == self._raiz:
            raise ValueError("Atualize a raiz antes de desativar esse nó.")
        if self._ler_estado_no(identificador) != _NO_ATIVO:
            raise ValueError("O nó já está inativo.")
        self._arquivo.seek(offset)
        escritos = self._arquivo.write(
            struct.pack(_FORMATO_ESTADO_NO, _NO_INATIVO)
        )
        if escritos != _TAMANHO_ESTADO_NO:
            raise OSError("Não foi possível desativar o nó.")
        # A posicao permanece no arquivo para que os IDs seguintes nao mudem.
        self._quantidade_nos_ativos -= 1
        self._gravar_cabecalho()
        self._arquivo.flush()

    def get_raiz(self) -> int:
        # A raiz e um metadado persistido no cabecalho, nao um objeto em memoria.
        self._garantir_aberto()
        return self._raiz

    def set_raiz(self, identificador: int) -> None:
        # A raiz so pode apontar para um no alocado e ativo, ou ser ausente.
        self._garantir_aberto()
        self._validar_id(identificador, permitir_ausente=True)
        if identificador != REFERENCIA_AUSENTE and identificador >= self._proximo_id:
            raise IndexError("A raiz deve apontar para um nó existente.")
        if (
            identificador != REFERENCIA_AUSENTE
            and self._ler_estado_no(identificador) != _NO_ATIVO
        ):
            raise ValueError("A raiz deve apontar para um nó ativo.")
        self._raiz = identificador
        if self._arquivo is not None:
            self._gravar_cabecalho()
            self._arquivo.flush()

    def fechar(self) -> None:
        # Libera o arquivo fisico; a reabertura le os metadados gravados.
        if self._fechado:
            return
        if self._arquivo is not None:
            self._arquivo.close()
            self._arquivo = None
        self._fechado = True

    def __enter__(self) -> "ArquivoB":
        self._garantir_aberto()
        return self

    def __exit__(self, tipo, valor, traceback) -> None:
        self.fechar()

    def _criar_arquivo(self) -> None:
        # x+b evita sobrescrever um arquivo que surgiu apos a verificacao inicial.
        self._arquivo = open(self._caminho, "x+b")
        self._gravar_cabecalho()
        self._arquivo.flush()

    def _tamanho_posicao(self) -> int:
        # Estado e NoB serializado formam o tamanho constante usado nos offsets.
        return _TAMANHO_ESTADO_NO + self.tamanho_no()

    def _ler_estado_no(self, identificador: int) -> int:
        # Valida o ID e consulta no arquivo se a posicao esta ativa ou inativa.
        if identificador < 0 or identificador >= self._proximo_id:
            raise IndexError("Identificador de nó inexistente.")
        self._arquivo.seek(
            _TAMANHO_CABECALHO + identificador * self._tamanho_posicao()
        )
        dados = self._arquivo.read(_TAMANHO_ESTADO_NO)
        if len(dados) != _TAMANHO_ESTADO_NO:
            raise ValueError("Estado do nó incompleto ou truncado.")
        estado = struct.unpack(_FORMATO_ESTADO_NO, dados)[0]
        if estado not in (_NO_ATIVO, _NO_INATIVO):
            raise ValueError("Estado de nó inválido.")
        return estado

    def _gravar_cabecalho(self) -> None:
        # Regrava os metadados para permitir recuperar a arvore ao reabrir o arquivo.
        dados = struct.pack(
            _FORMATO_CABECALHO,
            _MAGICA,
            _VERSAO,
            self._ordem,
            self._proximo_id,
            self._quantidade_nos_ativos,
            self._raiz,
        )
        self._arquivo.seek(0)
        escritos = self._arquivo.write(dados)
        if escritos != len(dados):
            raise OSError("Não foi possível gravar o cabeçalho inteiro.")

    def _validar_metadados(self) -> None:
        # Impede contadores ou raiz fora das posicoes alocadas.
        if self._proximo_id < 0:
            raise ValueError("Quantidade de nós inválida no cabeçalho.")
        if not 0 <= self._quantidade_nos_ativos <= self._proximo_id:
            raise ValueError("Quantidade de nós ativos inválida no cabeçalho.")
        if self._raiz != REFERENCIA_AUSENTE and not (
            0 <= self._raiz < self._proximo_id
        ):
            raise ValueError("Identificador de raiz inválido no cabeçalho.")

    def _validar_referencias(self, no: NoB) -> None:
        # Referencias de filhos devem ser ausentes ou IDs existentes e ativos.
        for filho in no.get_filhos():
            if filho == REFERENCIA_AUSENTE:
                continue
            if not 0 <= filho < self._proximo_id:
                raise IndexError("O nó referencia um identificador inexistente.")
            if self._arquivo is not None and self._ler_estado_no(filho) != _NO_ATIVO:
                raise ValueError("O nó referencia um filho inativo.")

    def _validar_no(self, no: NoB) -> None:
        # O conteudo gravado deve ser NoB da mesma ordem do arquivo.
        self._garantir_aberto()
        if not isinstance(no, NoB):
            raise TypeError("no deve ser uma instância de NoB.")
        if no.get_ordem() != self._ordem:
            raise ValueError("A ordem do nó não corresponde à do arquivo.")

    def _validar_id(self, identificador: int, permitir_ausente: bool = False) -> None:
        # IDs sao inteiros nao negativos; -1 so e aceito para referencias opcionais.
        if type(identificador) is not int:
            raise TypeError("O identificador deve ser um inteiro.")
        if permitir_ausente and identificador == REFERENCIA_AUSENTE:
            return
        if identificador < 0:
            raise ValueError("Identificador de nó inválido.")

    def _garantir_aberto(self) -> None:
        # Evita operar sobre um TAD fechado ou com o arquivo externo ja encerrado.
        if self._fechado:
            raise ValueError("O objeto de armazenamento foi fechado.")
        if self._ordem is None:
            raise ValueError("O armazenamento não foi inicializado.")
        if self._arquivo is not None and self._arquivo.closed:
            raise ValueError("O arquivo está fechado.")
