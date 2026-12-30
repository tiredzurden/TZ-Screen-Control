# Changelog

## [1.2.1] — 2026-12-30

### Corregido

- **Actualizaciones**: la comprobación ya apunta al repositorio correcto `tiredzurden/TZ-Screen-Control` en lugar del nombre antiguo `control-de-pantalla`; así el botón puede encontrar las releases.

## [1.2.0] — 2026-12-30

### Añadido

- **Idiomas**: español, inglés, alemán, portugués, francés, italiano y ruso, con selector **IDIOMA** en la cabecera y preferencia guardada en la configuración. El cambio se aplica al instante.
- **Estilos tipográficos**: selector **ESTILO** con 9 estilos (Neón, Orbitron, Rajdhani, Terminal, Compacto, Clásico, Amplio, Mono Grande y Minimalista) que cambian fuente, tamaños y espaciado; independiente de los temas de color.
- **Modo recogido**: panel compacto y desplazable con los controles, para ajustar sin cubrir la pantalla; se recuerda al abrir la app.
- **15 temas**: además de Océano, Bosque, Lavanda, Cobre, Grafito y Blanco (este último claro), se añaden Turquesa, Fucsia y Lima. Cada tema tiene nombre en español e inglés para la interfaz bilingüe.
- **Perfiles**: exportar/importar JSON, aplicar un perfil a todos los monitores y restablecer todos los monitores con confirmación.
- **Diagnóstico**: botón **Diagnóstico** en el pie y comando `control-pantalla --doctor`; comprueba ddcutil, permisos I2C, monitores, efectos KWin, HDR y configuración, y permite copiar/guardar el informe.
- **Actualizaciones**: botón **Actualizaciones** que consulta releases de GitHub, descarga y verifica el SHA-256 del tarball, hace copia de seguridad, reemplaza la app y la reinicia. El estado de éxito ya no usa verde saturado; el resumen del diagnóstico usa color neutro y el estado de error se marca aparte.

## [1.1.0] — 2026-12-30

### Añadido

- Perfiles con nombre: la sección **PERFILES** guarda el estado actual (brillo, contraste, temperatura/RGB, saturación/tinte, color y nitidez de software) como un perfil nombrado; carga, cambia y borra perfiles desde la interfaz. Se guardan en `~/.config/control-pantalla/config.json` (clave `profiles`).
- Botones **◀ Atrás** y **▶ Adelante** en el pie: retroceden o avanzan en el historial de cambios (deshacer/rehacer el último cambio aplicado).
- Detección del modo HDR de la sesión (KWin/Wayland) con indicador en la cabecera y botón para alternar el modo cuando el entorno lo permite.
- Tests de la detección de HDR en `ddc_core`.

## [1.0.0] — 2026-12-30

Primera versión pública.

### Añadido

- Aplicación PyQt6 **Control de Pantalla** con interfaz futurista y 6 temas (Neón Cian, Synthwave, Matrix, Ámbar Solar, Aurora, Crimson).
- Detección automática de monitores DDC/CI con `ddcutil detect --brief` y selector de monitor.
- Lectura de capacidades MCCS (`ddcutil capabilities`) para habilitar/ocultar controles según el monitor.
- Brillo (`0x10`) y contraste (`0x12`).
- Saturación (`0x8A`) y tinte (`0x90`) por DDC/CI cuando el monitor los soporta.
- Preset de color (`0x14`) con los valores declarados por el monitor.
- Temperatura de color 3000–10000 K y RGB manual (`0x16`/`0x18`/`0x1A`):
  - Detección y aprendizaje automático del preset Usuario de cada monitor.
  - Perfil guardado por monitor (valor neutro, máximos, códigos de preset aprendidos).
  - Escalado proporcional al neutro y máximo reales del monitor.
- Efecto KWin propio `kwin4_effect_color_tune` para saturación y tono en todo el escritorio.
- Efecto KWin `kwin4_effect_sharpener` (Unsharp Mask, AMD CAS y convolución 3×3) aplicado a todas las ventanas.
- Scripts `install.sh`, `uninstall.sh`, `build-effects.sh` y `make-release.sh`.
- Tests unitarios de parsers y conversión Kelvin ↔ RGB.
- Documentación en español, regla udev de ejemplo y post de publicación (`POST.md`).

### Cambios respecto a los efectos de terceros

- `kwin-effects/sharpener` está basado en `gnuts/kwin-effects-sharpener` v0.4.1 (GPL-3.0-or-later):
  - `WindowClasses` vacío ahora significa "todas las ventanas" en lugar de "ninguna".
  - Eliminado `Id` de `metadata.json` para evitar el aviso de KWin 6.8.
- `kwin-effects/color-tune` es de desarrollo propio para este proyecto.

### Notas conocidas

- Los plugins de KWin se compilan contra la versión instalada de KWin/Qt/KF6; hay que recompilarlos tras actualizar KDE Plasma.
- La temperatura de color por RGB requiere que el monitor exponga `VCP 0x16/0x18/0x1A`; si no, se usa el preset de color o el color por software.
- El primer ajuste de temperatura en un monitor nuevo puede tardar unos segundos mientras se aprende su preset Usuario.
- Algunos monitores (p. ej. MSI G27CQ4 E2 con firmware FALCON) leen `VCP 0x14` como `0x07` después de escribir las ganancias RGB aunque el modo Usuario siga activo; la app mantiene el estado confirmado en memoria y lo re-verifica al sincronizar.
