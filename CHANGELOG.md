# Changelog

## Em desenvolvimento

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
