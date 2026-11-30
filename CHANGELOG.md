# Changelog

## Em desenvolvimento

- A Central de DGs carrega banners WebP pelo leitor do Qt e registra detalhes
  de falhas de leitura no log de depuração. Quando uma arte falta ou está
  inválida, o cartão exibe a sigla ou o nome da DG.
- Incluídos os seis banners WebP originais em `assets/banners/`, com a
  exibição verificada na Central no Windows.
- Testes cobrem a presença e o carregamento das artes originais, o recorte
  central proporcional e a exibição do texto em caso de falha.
- Atualizada a expectativa do teste de configurações para a aba **Belial**.
