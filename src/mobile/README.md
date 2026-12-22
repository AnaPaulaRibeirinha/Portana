# Portana mobile

## Validar o login

Na pasta `src/mobile`, rode `flutter pub get` e inicie o app em debug. Use os botões de demonstração para verificar o destino de cada perfil sem iniciar a API.

```sh
flutter run
```

Para validar no Chrome, use a porta já permitida pelo CORS padrão da API.

```sh
flutter run -d chrome --web-port=3000
```

Para entrar com e-mail e senha, use uma conta ativa do banco. Com as dependências do backend instaladas e o banco configurado, execute `python -m uvicorn app.main:app` na pasta `src/backend`. O app usa `http://10.0.2.2:8000/api/v1` no emulador Android e `http://localhost:8000/api/v1` nas outras plataformas. Para outro ambiente, informe a URL completa da API, incluindo o prefixo.

```sh
flutter run --dart-define=PORTANA_API_URL=https://api.example.com/api/v1
```

O login consulta o perfil após receber o token e mantém a sessão em memória até sair ou fechar o app. Os botões de demonstração aparecem por padrão em debug e podem ser ocultados com `--dart-define=PORTANA_DEMO=false`.
