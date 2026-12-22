![Belial Timer — Antecipe a próxima mecânica de Digimon Masters Online](docs/vespra.webp)

<p align="center">
  <a href="https://github.com/ReiisuR/BelialTimer/releases"><b>Baixar para Windows</b></a> ·
  <a href="#primeira-partida">Primeira partida</a> ·
  <a href="#central-de-dgs">Central de DGs</a> ·
  <a href="CHANGELOG.md">Novidades</a>
</p>

**Belial Timer** é um cronômetro para a luta do Pesadelo em *Digimon Masters Online*. A janela compacta mostra quanto tempo falta para a próxima mecânica e qual vem depois. Os avisos sonoros ajudam você a acompanhar a sequência sem tirar os olhos da luta.

## Conheça a Vespra

<p align="center">
  <img src="docs/compacto.webp" width="440" alt="Demonstração do timer compacto em modo de teste. A Vespra abre as asas quando faltam três segundos e comemora após um clique.">
</p>

**Para ativar a Vespra**, abra **Configurações → Belial → Arte · timer compacto**, escolha **Vespra (animada)** e salve. A demonstração acima usa a sequência de teste.

A coruja cochila depois de 30 segundos de espera e acorda quando você inicia o timer. Com os alertas visuais ligados, ela abre as asas nos **três segundos finais** de cada contagem.

Fora do alerta, clique com o botão esquerdo para comemorar ou com o direito para ver a bronca. Você escolhe a reação. O timer não lê o resultado da luta.

## Primeira partida

1. Em [Releases](https://github.com/ReiisuR/BelialTimer/releases), procure o pacote `BelialTimer-windows-x64.zip`. Extraia a pasta inteira e abra `BelialTimer.exe` dentro de `BelialTimer`. Mantenha os arquivos juntos.
2. Na Central, abra **Configurações → Belial** e escolha a sequência de **teste** para conhecer os avisos antes de entrar na DG.
3. Selecione **Pesadelo → Abrir timer** e clique em **Iniciar timer**.
4. Para voltar à Central, use **Central**, **X** ou dê dois cliques na janela. Antes da luta, troque para a sequência **real**.

Na sequência real padrão, a primeira contagem dura cinco segundos até a **Remoção dos Buffs**. Em seguida, o visor já mostra quanto falta para a próxima mecânica.

O aplicativo ainda não tem assinatura digital e o Windows pode exibir um aviso de reputação. Use os pacotes publicados neste repositório. Se não houver um ZIP disponível, veja [como executar pelo código](#executar-pelo-código).

## Central de DGs

Pesquise por nome, sigla ou NPC, filtre por dificuldade e marque a estrela para salvar suas DGs favoritas no dispositivo.

| DG | O que você encontra |
| --- | --- |
| Pesadelo (Belial) | Timer compacto, alertas e sequência de teste |
| Terra do Nunca | Guia de sete mecânicas por faixa de HP |
| Imperador Digimon · Base do Imperador · Destruição e Regeneração · DarkWeb | NPC, localização e dificuldades de acesso |

### Ajustes rápidos

- **Geral** reúne os bipes, os alertas visuais e a transparência. Ajuste o fundo e as letras juntos ou separadamente. Pressione `Ctrl+Shift+O` para restaurar a opacidade total.
- **Belial** permite alternar entre teste e luta real e escolher a arte do compacto. Além da Vespra, você pode escolher entre cotovelo, sentada e deitada. A janela normal tem seleção independente.
- **Mecânicas** permite editar os nomes e os horários da sequência do Pesadelo.

Arraste a janela para posicioná-la. O aplicativo lembra onde você a deixou e ajusta a posição se o monitor mudar.

## Executar pelo código

No Windows, instale o **Python 3.12**. Baixe o projeto em **Code → Download ZIP**, extraia os arquivos e abra o PowerShell na pasta que contém `main.py`.

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 main.py
```

<details>
<summary><b>Desenvolvimento, testes e pacote para Windows</b></summary>

Para acompanhar as atualizações pelo Git, clone o projeto uma vez e instale as dependências acima na pasta do repositório.

```powershell
git clone https://github.com/ReiisuR/BelialTimer.git
cd BelialTimer
py -3.12 -m pip install -r requirements.txt
py -3.12 -m unittest discover -s tests -v
```

Gere o pacote de distribuição pelo PowerShell.

```powershell
py -3.12 -m pip install -r requirements-build.txt
.\build_release.ps1
```

O script gera `dist/BelialTimer-windows-x64.zip`. O envio de uma tag `v*` ao GitHub aciona a publicação automática de uma versão de teste.

[Guia de desenvolvimento](CONTRIBUTING.md) · [Roadmap](ROADMAP.md) · [Instruções para agentes](AGENTS.md)

</details>
