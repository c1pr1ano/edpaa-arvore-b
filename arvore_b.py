# Trabalho Pratico 1 - EDPAA - 2026/2
# Aluno: Fabio Cipriano Soave
# Matricula: 2025230364

"""Inicialização e busca em uma Árvore B armazenada em arquivo."""

from __future__ import annotations

import os
from collections import deque
from typing import Optional, Union

from arquivo_b import ArquivoB
from no_b import NoB, REFERENCIA_AUSENTE


_TIPO_CAMINHO = Union[str, bytes, os.PathLike]
_VALOR_MINIMO_INTEIRO = -(1 << 63)
_VALOR_MAXIMO_INTEIRO = (1 << 63) - 1


class ArvoreB:
    """Controla a arvore B persistida sem manter todos os nos em memoria.

    Os algoritmos mantem IDs e carregam cada NoB por ArquivoB quando precisam
    visitar ou alterar uma posicao da arvore.
    """

    def __init__(self, caminho: _TIPO_CAMINHO, ordem: Optional[int] = None) -> None:
        """Abre ou inicializa o armazenamento que guarda a raiz e os nos."""
        self._arquivo = ArquivoB(caminho, ordem)

    def get_ordem(self) -> int:
        return self._arquivo.get_ordem()

    def get_raiz(self) -> int:
        return self._arquivo.get_raiz()

    def esta_vazia(self) -> bool:
        return self.get_raiz() == REFERENCIA_AUSENTE

    def buscar(self, chave: int) -> Optional[int]:
        """Procura a chave da raiz ate encontra-la ou chegar a uma folha.

        Como na busca em arvore B apresentada na Aula 19, as chaves ordenadas
        delimitam o intervalo do filho a visitar. None indica ausencia; zero
        continua sendo um registro valido.
        """
        self._validar_chave(chave)

        identificador = self.get_raiz()
        nos_visitados = set()

        while identificador != REFERENCIA_AUSENTE:
            if identificador in nos_visitados:
                raise ValueError("Referência cíclica encontrada na árvore.")
            nos_visitados.add(identificador)

            # Cada visita carrega apenas o no corrente do armazenamento binario.
            no = self._arquivo.ler_no(identificador)
            chaves = no.get_chaves()
            indice = 0
            while indice < len(chaves) and chave > chaves[indice]:
                indice += 1

            if indice < len(chaves) and chave == chaves[indice]:
                return no.get_registro(indice)
            if no.eh_folha():
                return None

            # Se nao encontrou a chave, este filho corresponde ao intervalo buscado.
            identificador = no.get_filho(indice)
            if identificador == REFERENCIA_AUSENTE:
                raise ValueError("Nó interno referencia um filho ausente.")

        return None

    def percorrer_em_largura(self) -> tuple[tuple[tuple[int, ...], ...], ...]:
        """Retorna as chaves agrupadas em niveis, da raiz para as folhas.

        A fila visita os filhos da esquerda para a direita; cada nivel pode
        entao ser formatado como uma linha da saida exigida no enunciado.
        """
        raiz = self.get_raiz()
        if raiz == REFERENCIA_AUSENTE:
            return ()

        niveis = []
        fila = deque([raiz])
        visitados = set()

        while fila:
            # O tamanho atual da fila separa os nos deste nivel dos seguintes.
            quantidade_nos_nivel = len(fila)
            chaves_nivel = []
            for _ in range(quantidade_nos_nivel):
                identificador = fila.popleft()
                if identificador in visitados:
                    raise ValueError("Referência cíclica encontrada na árvore.")
                visitados.add(identificador)

                no = self._arquivo.ler_no(identificador)
                chaves_nivel.append(no.get_chaves())
                fila.extend(no.get_filhos())
            niveis.append(tuple(chaves_nivel))

        return tuple(niveis)

    def inserir(self, chave: int, registro: int) -> None:
        """Insere ou atualiza um par chave/registro e propaga divisoes.

        A descida termina em folha, como na insercao de arvore B da Aula 19.
        Esta implementacao deixa o overflow temporario em memoria e resolve-o
        de baixo para cima; um no acima de d - 1 chaves nunca e gravado.
        """
        self._validar_chave(chave)
        self._validar_registro(registro)

        if self.esta_vazia():
            # A primeira chave forma uma raiz folha e inicia o arquivo de nos.
            raiz = NoB(self.get_ordem(), True, [chave], [registro])
            identificador = self._arquivo.criar_no(raiz)
            self._arquivo.set_raiz(identificador)
            return

        caminho = []
        identificador = self.get_raiz()
        nos_visitados = set()

        while True:
            if identificador in nos_visitados:
                raise ValueError("Referência cíclica encontrada na árvore.")
            nos_visitados.add(identificador)

            no = self._arquivo.ler_no(identificador)
            chaves = list(no.get_chaves())
            registros = list(no.get_registros())
            indice = self._indice_chave(chaves, chave)

            if indice < len(chaves) and chaves[indice] == chave:
                # Chaves sao unicas; uma repeticao substitui o registro associado.
                registros[indice] = registro
                no.definir_conteudo(
                    chaves, registros, no.get_filhos(), no.eh_folha()
                )
                self._arquivo.atualizar_no(identificador, no)
                return

            if no.eh_folha():
                # Toda chave nova desce ate uma folha e e inserida em ordem.
                chaves.insert(indice, chave)
                registros.insert(indice, registro)
                temporario = NoB(
                    self.get_ordem(), True, chaves, registros
                )
                if len(chaves) <= self.get_ordem() - 1:
                    self._arquivo.atualizar_no(identificador, temporario)
                    return

                # O no com d chaves existe apenas em memoria ate ser dividido.
                promovida, registro_promovido, novo_filho = self._dividir_no(
                    identificador, temporario
                )
                break

            # Cada par no/indice foi guardado na descida para propagar a promocao.
            caminho.append((identificador, indice))
            identificador = no.get_filho(indice)
            if identificador == REFERENCIA_AUSENTE:
                raise ValueError("Nó interno referencia um filho ausente.")

        while caminho:
            identificador_pai, indice_filho = caminho.pop()
            pai = self._arquivo.ler_no(identificador_pai)
            chaves_pai = list(pai.get_chaves())
            registros_pai = list(pai.get_registros())
            filhos_pai = list(pai.get_filhos())

            chaves_pai.insert(indice_filho, promovida)
            registros_pai.insert(indice_filho, registro_promovido)
            filhos_pai.insert(indice_filho + 1, novo_filho)
            temporario = NoB(
                self.get_ordem(),
                pai.eh_folha(),
                chaves_pai,
                registros_pai,
                filhos_pai,
            )

            if len(chaves_pai) <= self.get_ordem() - 1:
                self._arquivo.atualizar_no(identificador_pai, temporario)
                return

            # Se o pai tambem excedeu d - 1 chaves, divide e continua subindo.
            promovida, registro_promovido, novo_filho = self._dividir_no(
                identificador_pai, temporario
            )

        # A promocao que ultrapassa a antiga raiz cria uma nova raiz interna.
        nova_raiz = NoB(
            self.get_ordem(),
            False,
            [promovida],
            [registro_promovido],
            [self.get_raiz(), novo_filho],
        )
        novo_id_raiz = self._arquivo.criar_no(nova_raiz)
        self._arquivo.set_raiz(novo_id_raiz)

    def _dividir_no(self, identificador: int, no: NoB) -> tuple[int, int, int]:
        """Divide o no em overflow e retorna a mediana inferior com seu registro.

        A aula apresenta a promocao da chave mediana; aqui a convencao concreta
        e o indice (n - 1) // 2, que escolhe a mediana inferior quando ha duas
        centrais. Os filhos sao separados junto com as chaves de seus intervalos.
        """
        chaves = list(no.get_chaves())
        registros = list(no.get_registros())
        filhos = list(no.get_filhos())
        mediana = (len(chaves) - 1) // 2

        esquerdo = NoB(
            self.get_ordem(),
            no.eh_folha(),
            chaves[:mediana],
            registros[:mediana],
            filhos[: mediana + 1] if not no.eh_folha() else (),
        )
        direito = NoB(
            self.get_ordem(),
            no.eh_folha(),
            chaves[mediana + 1 :],
            registros[mediana + 1 :],
            filhos[mediana + 1 :] if not no.eh_folha() else (),
        )

        # O novo filho precisa existir antes que os pais apontem para ele.
        novo_id = self._arquivo.criar_no(direito)
        self._arquivo.atualizar_no(identificador, esquerdo)
        return chaves[mediana], registros[mediana], novo_id

    @staticmethod
    def _indice_chave(chaves: list[int], chave: int) -> int:
        """Retorna o intervalo ordenado que contem a chave ou seu ponto de insercao."""
        indice = 0
        while indice < len(chaves) and chave > chaves[indice]:
            indice += 1
        return indice

    def fechar(self) -> None:
        self._arquivo.fechar()

    def __enter__(self) -> "ArvoreB":
        self._arquivo.__enter__()
        return self

    def __exit__(self, tipo, valor, traceback) -> None:
        self.fechar()

    @staticmethod
    def _validar_chave(chave: int) -> None:
        if type(chave) is not int:
            raise TypeError("A chave deve ser um inteiro.")
        if not _VALOR_MINIMO_INTEIRO <= chave <= _VALOR_MAXIMO_INTEIRO:
            raise ValueError("A chave não cabe em um inteiro assinado de 64 bits.")

    @staticmethod
    def _validar_registro(registro: int) -> None:
        if type(registro) is not int:
            raise TypeError("O registro deve ser um inteiro.")
        if not _VALOR_MINIMO_INTEIRO <= registro <= _VALOR_MAXIMO_INTEIRO:
            raise ValueError("O registro não cabe em um inteiro assinado de 64 bits.")

    def remover(self, chave: int) -> bool:
        """Remove uma chave e repara underflows ao retornar da recursao.

        Retorna True se a chave existia. A descida localiza a chave primeiro;
        redistribuicoes e fusoes ocorrem depois da remocao, bottom-up.
        """
        self._validar_chave(chave)
        if self.esta_vazia():
            return False

        raiz_antiga = self.get_raiz()
        removida = self._remover_recursivo(raiz_antiga, chave)
        if not removida:
            return False

        # Uma fusao pode esvaziar a raiz; reduz a altura ou torna a arvore vazia.
        raiz = self.get_raiz()
        no_raiz = self._arquivo.ler_no(raiz)
        if no_raiz.get_numero_chaves() == 0:
            if no_raiz.eh_folha():
                self._arquivo.set_raiz(REFERENCIA_AUSENTE)
            else:
                filhos = no_raiz.get_filhos()
                if len(filhos) != 1:
                    raise ValueError("Raiz interna vazia deve ter exatamente um filho.")
                self._arquivo.set_raiz(filhos[0])
            self._arquivo.desativar_no(raiz)
        return True

    def _remover_recursivo(self, identificador: int, chave: int) -> bool:
        """Remove no nivel encontrado e repara o filho ao desempilhar a recursao."""
        no = self._arquivo.ler_no(identificador)
        chaves = list(no.get_chaves())
        registros = list(no.get_registros())
        indice = self._indice_chave(chaves, chave)
        encontrou = indice < len(chaves) and chaves[indice] == chave

        if encontrou and no.eh_folha():
            # A chave e seu registro ocupam a mesma posicao e saem juntos.
            del chaves[indice]
            del registros[indice]
            atualizado = NoB(self.get_ordem(), True, chaves, registros)
            self._arquivo.atualizar_no(identificador, atualizado)
            return True

        if encontrou:
            # Substitui por predecessor; a chave e seu dado associado sao movidos.
            filhos = no.get_filhos()
            chave_predecessora, registro_predecessor = (
                self._obter_predecessor(filhos[indice])
            )
            chaves[indice] = chave_predecessora
            registros[indice] = registro_predecessor
            atualizado = NoB(
                self.get_ordem(),
                False,
                chaves,
                registros,
                filhos,
            )
            self._arquivo.atualizar_no(identificador, atualizado)
            if not self._remover_recursivo(filhos[indice], chave_predecessora):
                raise ValueError("Não foi possível remover o predecessor.")
            # A remocao do predecessor pode deixar seu ramo abaixo do minimo.
            self._corrigir_underflow(identificador, indice)
            return True

        if no.eh_folha():
            return False

        filho = no.get_filho(indice)
        if not self._remover_recursivo(filho, chave):
            return False
        # Rebalanceia somente apos confirmar a remocao no filho.
        self._corrigir_underflow(identificador, indice)
        return True

    def _obter_predecessor(self, identificador: int) -> tuple[int, int]:
        """Busca a maior chave e o registro correspondente na subarvore esquerda."""
        visitados = set()
        while True:
            if identificador in visitados:
                raise ValueError("Referência cíclica encontrada na árvore.")
            visitados.add(identificador)
            no = self._arquivo.ler_no(identificador)
            if no.eh_folha():
                if no.get_numero_chaves() == 0:
                    raise ValueError("Não há predecessor na subárvore.")
                indice = no.get_numero_chaves() - 1
                return no.get_chave(indice), no.get_registro(indice)
            identificador = no.get_filho(no.get_numero_chaves())

    def _corrigir_underflow(self, identificador_pai: int, indice_filho: int) -> None:
        """Restaura a ocupacao minima usando emprestimo ou fusao com um irmao."""
        pai = self._arquivo.ler_no(identificador_pai)
        chaves_pai = list(pai.get_chaves())
        registros_pai = list(pai.get_registros())
        filhos_pai = list(pai.get_filhos())
        identificador_filho = filhos_pai[indice_filho]
        filho = self._arquivo.ler_no(identificador_filho)
        # Equivale a ceil(d / 2) - 1 chaves nos nos que nao sao a raiz.
        minimo = (self.get_ordem() + 1) // 2 - 1

        if filho.get_numero_chaves() >= minimo:
            return

        irmao_esquerdo = (
            self._arquivo.ler_no(filhos_pai[indice_filho - 1])
            if indice_filho > 0
            else None
        )
        irmao_direito = (
            self._arquivo.ler_no(filhos_pai[indice_filho + 1])
            if indice_filho + 1 < len(filhos_pai)
            else None
        )

        # Prefere emprestar da esquerda; se nao puder, tenta o irmao direito.
        if irmao_esquerdo is not None and irmao_esquerdo.get_numero_chaves() > minimo:
            self._emprestar_do_irmao_esquerdo(
                identificador_filho,
                filho,
                filhos_pai[indice_filho - 1],
                irmao_esquerdo,
                chaves_pai,
                registros_pai,
                indice_filho - 1,
                identificador_pai,
                filhos_pai,
            )
            return

        if irmao_direito is not None and irmao_direito.get_numero_chaves() > minimo:
            self._emprestar_do_irmao_direito(
                identificador_filho,
                filho,
                filhos_pai[indice_filho + 1],
                irmao_direito,
                chaves_pai,
                registros_pai,
                indice_filho,
                identificador_pai,
                filhos_pai,
            )
            return

        # Sem irmao com sobra, incorpora o separador do pai numa fusao.
        if irmao_esquerdo is not None:
            self._fundir_com_irmao_esquerdo(
                identificador_filho,
                filho,
                filhos_pai[indice_filho - 1],
                irmao_esquerdo,
                chaves_pai,
                registros_pai,
                filhos_pai,
                indice_filho - 1,
                identificador_pai,
                pai.eh_folha(),
            )
        elif irmao_direito is not None:
            self._fundir_com_irmao_direito(
                identificador_filho,
                filho,
                filhos_pai[indice_filho + 1],
                irmao_direito,
                chaves_pai,
                registros_pai,
                filhos_pai,
                indice_filho,
                identificador_pai,
                pai.eh_folha(),
            )
        else:
            raise ValueError("Underflow sem irmão adjacente.")

    def _emprestar_do_irmao_esquerdo(
        self,
        id_filho: int,
        filho: NoB,
        id_irmao: int,
        irmao: NoB,
        chaves_pai: list[int],
        registros_pai: list[int],
        indice_separador: int,
        id_pai: int,
        filhos_pai: list[int],
    ) -> None:
        """Move o separador do pai ao filho e sobe a maior chave do irmao."""
        chaves_filho = list(filho.get_chaves())
        registros_filho = list(filho.get_registros())
        chaves_irmao = list(irmao.get_chaves())
        registros_irmao = list(irmao.get_registros())
        filhos_filho = list(filho.get_filhos())
        filhos_irmao = list(irmao.get_filhos())
        sep_chave = chaves_pai[indice_separador]
        sep_registro = registros_pai[indice_separador]

        chaves_filho.insert(0, sep_chave)
        registros_filho.insert(0, sep_registro)
        chaves_pai[indice_separador] = chaves_irmao.pop()
        registros_pai[indice_separador] = registros_irmao.pop()
        if not filho.eh_folha():
            # Em nos internos, transfere tambem o filho extremo que acompanha a chave.
            filhos_filho.insert(0, filhos_irmao.pop())

        novo_filho = NoB(
            self.get_ordem(),
            filho.eh_folha(),
            chaves_filho,
            registros_filho,
            filhos_filho,
        )
        novo_irmao = NoB(
            self.get_ordem(),
            irmao.eh_folha(),
            chaves_irmao,
            registros_irmao,
            filhos_irmao,
        )
        self._arquivo.atualizar_no(id_filho, novo_filho)
        self._arquivo.atualizar_no(id_irmao, novo_irmao)
        self._gravar_pai(
            id_pai, chaves_pai, registros_pai, filhos_pai
        )

    def _emprestar_do_irmao_direito(
        self,
        id_filho: int,
        filho: NoB,
        id_irmao: int,
        irmao: NoB,
        chaves_pai: list[int],
        registros_pai: list[int],
        indice_separador: int,
        id_pai: int,
        filhos_pai: list[int],
    ) -> None:
        """Move o separador do pai ao filho e sobe a menor chave do irmao."""
        chaves_filho = list(filho.get_chaves())
        registros_filho = list(filho.get_registros())
        chaves_irmao = list(irmao.get_chaves())
        registros_irmao = list(irmao.get_registros())
        filhos_filho = list(filho.get_filhos())
        filhos_irmao = list(irmao.get_filhos())
        sep_chave = chaves_pai[indice_separador]
        sep_registro = registros_pai[indice_separador]

        chaves_filho.append(sep_chave)
        registros_filho.append(sep_registro)
        chaves_pai[indice_separador] = chaves_irmao.pop(0)
        registros_pai[indice_separador] = registros_irmao.pop(0)
        if not filho.eh_folha():
            # Mantem os intervalos das subarvores ao transferir o filho extremo.
            filhos_filho.append(filhos_irmao.pop(0))

        novo_filho = NoB(
            self.get_ordem(),
            filho.eh_folha(),
            chaves_filho,
            registros_filho,
            filhos_filho,
        )
        novo_irmao = NoB(
            self.get_ordem(),
            irmao.eh_folha(),
            chaves_irmao,
            registros_irmao,
            filhos_irmao,
        )
        self._arquivo.atualizar_no(id_filho, novo_filho)
        self._arquivo.atualizar_no(id_irmao, novo_irmao)
        self._gravar_pai(
            id_pai, chaves_pai, registros_pai, filhos_pai
        )

    def _fundir_com_irmao_esquerdo(
        self,
        id_filho: int,
        filho: NoB,
        id_irmao: int,
        irmao: NoB,
        chaves_pai: list[int],
        registros_pai: list[int],
        filhos_pai: list[int],
        indice_separador: int,
        id_pai: int,
        pai_folha: bool,
    ) -> None:
        """Combina irmao esquerdo, separador do pai e filho em underflow."""
        chaves_fundidas = list(irmao.get_chaves())
        registros_fundidos = list(irmao.get_registros())
        chaves_fundidas.append(chaves_pai.pop(indice_separador))
        registros_fundidos.append(registros_pai.pop(indice_separador))
        chaves_fundidas.extend(filho.get_chaves())
        registros_fundidos.extend(filho.get_registros())
        filhos_fundidos = list(irmao.get_filhos()) + list(filho.get_filhos())
        self._validar_tamanho_fusao(chaves_fundidas)

        fundido = NoB(
            self.get_ordem(),
            filho.eh_folha(),
            chaves_fundidas,
            registros_fundidos,
            filhos_fundidos,
        )
        del filhos_pai[indice_separador + 1]
        self._arquivo.atualizar_no(id_irmao, fundido)
        self._gravar_pai(
            id_pai, chaves_pai, registros_pai, filhos_pai, pai_folha
        )
        self._arquivo.desativar_no(id_filho)

    def _fundir_com_irmao_direito(
        self,
        id_filho: int,
        filho: NoB,
        id_irmao: int,
        irmao: NoB,
        chaves_pai: list[int],
        registros_pai: list[int],
        filhos_pai: list[int],
        indice_separador: int,
        id_pai: int,
        pai_folha: bool,
    ) -> None:
        """Combina filho em underflow, separador do pai e irmao direito."""
        chaves_fundidas = list(filho.get_chaves())
        registros_fundidos = list(filho.get_registros())
        chaves_fundidas.append(chaves_pai.pop(indice_separador))
        registros_fundidos.append(registros_pai.pop(indice_separador))
        chaves_fundidas.extend(irmao.get_chaves())
        registros_fundidos.extend(irmao.get_registros())
        filhos_fundidos = list(filho.get_filhos()) + list(irmao.get_filhos())
        self._validar_tamanho_fusao(chaves_fundidas)

        fundido = NoB(
            self.get_ordem(),
            filho.eh_folha(),
            chaves_fundidas,
            registros_fundidos,
            filhos_fundidos,
        )
        del filhos_pai[indice_separador + 1]
        self._arquivo.atualizar_no(id_filho, fundido)
        self._gravar_pai(
            id_pai, chaves_pai, registros_pai, filhos_pai, pai_folha
        )
        self._arquivo.desativar_no(id_irmao)

    def _gravar_pai(
        self,
        identificador: int,
        chaves: list[int],
        registros: list[int],
        filhos: list[int],
        folha: Optional[bool] = None,
    ) -> None:
        """Reconstrui e grava o pai com as listas de chaves, dados e filhos."""
        if folha is None:
            folha = self._arquivo.ler_no(identificador).eh_folha()
        pai = NoB(self.get_ordem(), folha, chaves, registros, filhos)
        self._arquivo.atualizar_no(identificador, pai)

    def _validar_tamanho_fusao(self, chaves: list[int]) -> None:
        """Impede que a concatenacao ultrapasse a capacidade maxima d - 1."""
        if len(chaves) > self.get_ordem() - 1:
            raise ValueError("A fusão excederia a capacidade máxima do nó.")
