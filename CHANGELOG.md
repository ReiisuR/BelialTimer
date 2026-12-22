# Changelog

## Em desenvolvimento

- A Vespra chega ao timer compacto como opção de arte animada. Ela reage à contagem e aos cliques sem alterar a sequência de mecânicas.
- O README ganha uma nova capa e uma demonstração animada do timer.

- Central cinematográfica baseada no mockup aprovado: destaque da DG selecionada, painel de acesso, seis cartões com textos sobre as artes, iluminação temática, busca e filtros.
- Favoritos persistentes no dispositivo; seleção por clique ou teclado e ação principal contextual. Grade adaptável de duas, três ou seis colunas.
- Timer compacto com arte em área própria, contador e controles redesenhados, preservando a resolução e o motor.
- Preferências separadas em Geral, Belial e Mecânicas, com prévias e ações de salvar/cancelar.
- Guia Neverland e janela normal legada receberam a paleta atualizada.
- 118 testes passaram em Linux/Qt offscreen com APIs Windows simuladas; teste nativo no Windows pendente.

- A barra lateral da Central se adapta ao botão **Configurações**. Os cartões
  indicam se abrem um timer, um guia ou as informações de acesso.

- Recuperado o painel da Terra do Nunca da versão local, com resumo por HP,
  detalhes e dicas, moldura original e retorno à Central.

- A Central de DGs carrega banners WebP pelo leitor do Qt e registra detalhes
  de falhas de leitura no log de depuração. Quando uma arte falta ou está
  inválida, o cartão exibe a sigla ou o nome da DG.
- Incluídos os seis banners WebP originais em `assets/banners/`, com a
  exibição verificada na Central no Windows.
- Testes cobrem a presença e o carregamento das artes originais, o recorte
  central proporcional e a exibição do texto em caso de falha.
- Atualizada a expectativa do teste de configurações para a aba **Belial**.
