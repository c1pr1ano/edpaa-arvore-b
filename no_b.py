# Trabalho Pratico 1 - EDPAA - 2026/2
# Aluno: Fabio Cipriano Soave
# Matricula: 2025230364

"""TAD opaco para um nó de Árvore B."""

from __future__ import annotations

import struct
from collections.abc import Iterable
from typing import Optional


REFERENCIA_AUSENTE = -1
_FORMATO_CABECALHO_NO = "<IB"
_FORMATO_INTEIRO = "q"
_VALOR_MAXIMO_INTEIRO = (1 << 63) - 1
_VALOR_MINIMO_INTEIRO = -(1 << 63)


def _validar_ordem(ordem: int) -> None:
    # A ordem d define ate d filhos e, portanto, no maximo d - 1 chaves.
    if type(ordem) is not int or ordem < 3:
        raise ValueError("A ordem da árvore deve ser um inteiro maior ou igual a 3.")


def _validar_inteiro(valor: int, nome: str) -> None:
    if type(valor) is not int:
        raise TypeError("{} deve ser um inteiro.".format(nome))
    if not _VALOR_MINIMO_INTEIRO <= valor <= _VALOR_MAXIMO_INTEIRO:
        raise ValueError("{} não cabe em um inteiro assinado de 64 bits.".format(nome))


def _formato_no(ordem: int) -> str:
    _validar_ordem(ordem)
    capacidade_chaves = ordem - 1
    # O layout reserva campos para d - 1 chaves, seus registros e d filhos.
    # Esse tamanho fixo permite localizar cada no por deslocamento no arquivo.
    return (
        _FORMATO_CABECALHO_NO
        + _FORMATO_INTEIRO * (capacidade_chaves * 2 + ordem)
    )


class NoB:
    """TAD opaco que representa um no e protege a consistencia de seu conteudo.

    Como na definicao de arvore B da Aula 19, cada chave permanece associada
    ao seu registro; nos internos tambem separam os intervalos dos filhos.
    Nos folha nao possuem filhos, enquanto nos internos possuem uma referencia
    para cada intervalo entre chaves, totalizando uma referencia a mais que
    o numero de chaves. As referencias sao IDs numericos do arquivo binario.
    """

    def __init__(
        self,
        ordem: int,
        folha: bool,
        chaves: Iterable[int] = (),
        registros: Iterable[int] = (),
        filhos: Iterable[int] = (),
    ) -> None:
        _validar_ordem(ordem)
        if type(folha) is not bool:
            raise TypeError("folha deve ser um booleano.")

        self._ordem = ordem
        self._folha = True
        self._chaves: list[int] = []
        self._registros: list[int] = []
        self._filhos: list[int] = []
        self.definir_conteudo(chaves, registros, filhos, folha)

    @classmethod
    def capacidade_chaves(cls, ordem: int) -> int:
        # A capacidade persistida segue a definicao: no maximo d - 1 chaves.
        _validar_ordem(ordem)
        return ordem - 1

    @classmethod
    def tamanho_em_bytes(cls, ordem: int) -> int:
        # struct calcula o tamanho exato da representacao fixa de cada no.
        return struct.calcsize(_formato_no(ordem))

    def get_ordem(self) -> int:
        return self._ordem

    def get_numero_chaves(self) -> int:
        return len(self._chaves)

    def eh_folha(self) -> bool:
        return self._folha

    def set_folha(self, folha: bool) -> None:
        self.definir_conteudo(
            self._chaves, self._registros, self._filhos, folha
        )

    def get_chaves(self) -> tuple[int, ...]:
        return tuple(self._chaves)

    def get_registros(self) -> tuple[int, ...]:
        return tuple(self._registros)

    def get_filhos(self) -> tuple[int, ...]:
        return tuple(self._filhos)

    def get_chave(self, indice: int) -> int:
        return self._chaves[indice]

    def get_registro(self, indice: int) -> int:
        return self._registros[indice]

    def get_filho(self, indice: int) -> int:
        return self._filhos[indice]

    def definir_chaves_registros(
        self, chaves: Iterable[int], registros: Iterable[int]
    ) -> None:
        self.definir_conteudo(chaves, registros, self._filhos)

    def definir_conteudo(
        self,
        chaves: Iterable[int],
        registros: Iterable[int],
        filhos: Iterable[int],
        folha: Optional[bool] = None,
    ) -> None:
        """Substitui chaves, registros e filhos em uma unica validacao."""
        novas_chaves = list(chaves)
        novos_registros = list(registros)
        novos_filhos = list(filhos)
        nova_folha = self._folha if folha is None else folha
        if type(nova_folha) is not bool:
            raise TypeError("folha deve ser um booleano.")

        # A insercao pode exceder d - 1 chaves antes da divisao bottom-up.
        # Esse estado existe apenas em memoria e nao pode ser serializado.
        capacidade_temporaria = self._ordem
        if len(novas_chaves) > capacidade_temporaria:
            raise ValueError("O nó excede a capacidade temporária de chaves.")
        if len(novas_chaves) != len(novos_registros):
            raise ValueError("Cada chave deve ter exatamente um registro associado.")
        if len(novos_filhos) > self._ordem + 1:
            raise ValueError("O nó excede a capacidade temporária de filhos.")

        for chave in novas_chaves:
            _validar_inteiro(chave, "chave")
        for registro in novos_registros:
            _validar_inteiro(registro, "registro")
        # A posicao de cada registro acompanha a chave correspondente.
        if any(a >= b for a, b in zip(novas_chaves, novas_chaves[1:])):
            raise ValueError("As chaves devem estar em ordem estritamente crescente.")

        # Folhas nao tem filhos; em nos internos ha um filho por intervalo.
        if nova_folha and novos_filhos:
            raise ValueError("Um nó folha não pode ter filhos.")
        if not nova_folha and len(novos_filhos) != len(novas_chaves) + 1:
            raise ValueError("A quantidade de filhos não corresponde às chaves.")
        for filho in novos_filhos:
            _validar_inteiro(filho, "identificador do filho")
            # -1 representa ausencia; os demais IDs sao validados pelo arquivo.
            if filho < REFERENCIA_AUSENTE:
                raise ValueError("Identificador de filho inválido.")

        # So altera o objeto depois que todo o novo conteudo passou nas regras.
        self._chaves = novas_chaves
        self._registros = novos_registros
        self._filhos = novos_filhos
        self._folha = nova_folha

    def set_chave(self, indice: int, chave: int, registro: int) -> None:
        novas_chaves = self._chaves.copy()
        novos_registros = self._registros.copy()
        novas_chaves[indice] = chave
        novos_registros[indice] = registro
        self.definir_chaves_registros(novas_chaves, novos_registros)

    def definir_filhos(self, filhos: Iterable[int]) -> None:
        self.definir_conteudo(self._chaves, self._registros, filhos)

    def set_filho(self, indice: int, filho: int) -> None:
        novos_filhos = self._filhos.copy()
        novos_filhos[indice] = filho
        self.definir_filhos(novos_filhos)

    def para_bytes(self) -> bytes:
        quantidade = len(self._chaves)
        # Um no em overflow deve ser dividido antes de chegar ao arquivo.
        if quantidade > self.capacidade_chaves(self._ordem):
            raise ValueError("O nó excede sua capacidade física de chaves.")
        if not self._folha and len(self._filhos) != quantidade + 1:
            raise ValueError("A quantidade de filhos não corresponde às chaves.")

        # Campos sem uso sao preenchidos para manter todos os nos do mesmo tamanho.
        chaves = self._chaves + [0] * (self.capacidade_chaves(self._ordem) - quantidade)
        registros = self._registros + [0] * (
            self.capacidade_chaves(self._ordem) - quantidade
        )
        filhos = self._filhos + [REFERENCIA_AUSENTE] * (
            self._ordem - len(self._filhos)
        )
        valores = [quantidade, int(self._folha)] + chaves + registros + filhos
        # struct.pack converte os campos do no em bytes, seguindo o layout fixo.
        return struct.pack(_formato_no(self._ordem), *valores)

    def to_bytes(self) -> bytes:
        return self.para_bytes()

    @classmethod
    def de_bytes(cls, dados: bytes, ordem: int) -> "NoB":
        # A leitura exige o tamanho esperado e rejeita estados binarios invalidos.
        formato = _formato_no(ordem)
        tamanho = struct.calcsize(formato)
        if len(dados) != tamanho:
            raise ValueError(
                "Representação binária de tamanho inválido: esperado {}, recebido {}."
                .format(tamanho, len(dados))
            )

        try:
            valores = struct.unpack(formato, dados)
        except struct.error as erro:
            raise ValueError("Representação binária inválida.") from erro

        quantidade, folha = valores[:2]
        capacidade = cls.capacidade_chaves(ordem)
        if quantidade > capacidade:
            raise ValueError("Número de chaves inválido na representação binária.")
        if folha not in (0, 1):
            raise ValueError("Indicador de folha inválido na representação binária.")

        inicio_chaves = 2
        chaves = list(valores[inicio_chaves : inicio_chaves + capacidade])
        inicio_registros = inicio_chaves + capacidade
        registros = list(valores[inicio_registros : inicio_registros + capacidade])
        filhos = list(valores[inicio_registros + capacidade :])

        if any(chaves[quantidade:]) or any(registros[quantidade:]):
            raise ValueError("Campos reservados do nó contêm dados inconsistentes.")
        if any(filho < REFERENCIA_AUSENTE for filho in filhos):
            raise ValueError("Identificador de filho inválido na representação binária.")
        # Fora dos filhos usados pelo no, todo campo deve conter ausencia.
        quantidade_filhos = 0 if folha else quantidade + 1
        if any(filho != REFERENCIA_AUSENTE for filho in filhos[quantidade_filhos:]):
            raise ValueError("Referência de filho fora do intervalo está preenchida.")

        no = cls(
            ordem,
            bool(folha),
            chaves[:quantidade],
            registros[:quantidade],
            filhos[:quantidade_filhos],
        )
        return no

    @classmethod
    def from_bytes(cls, dados: bytes, ordem: int) -> "NoB":
        return cls.de_bytes(dados, ordem)
