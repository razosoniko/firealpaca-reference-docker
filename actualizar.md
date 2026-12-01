1. hacer que el volteo de la referencia tambien aplique si volteo el lienzo con las acciones [mirror view] o [mirror view arround canvas]

2. hacer que el docker recuerde las imagenes usadas (incluidas las pestañas) sin importar si se cierra krita, una especie de carpeta temporal que las guarde hasta que se borren manualmente del docker, que funcione en linux y windows.

3. mover los iconos en la parte de arriba
##### de izquierda a derecha:
- file (sera un icono de documento).
- image settings (un icono de imagen con engranaje o llave de trinquete o busca un icono apropiado).
- UI settings (un icono de engranage o busca un icono apropiado).
- un bote de basura (para eliminar la referencia).
- lupa - (resta zoom).
- otra lupa o algo parecido para reiniciar el zoom.
- lupa + (aumenta zoom).
- cuentagotas.
- conserva los 2 iconos que ya estan para reflejar la referencia horizontal y verticalmente.
- flecha antihorario (gira la referencia 15 grados a la izquierda). 
- un icono de brujula o algo asi (para reiniciar la rotacion).
- flecha sentido horario (gira la referencia 15 grados a la derecha).
- conserva el circulo que controla la rotacion y su indicador de grados (el indicador creo que tiene un bug, muestra 360° pero tambien 0°, solo conserva 0°)

- tambien se debe poder comprimir el ancho del docker y los iconos que no quepan se deben ocultar: agregar un icono de unas flechas donde se despligue una lista con los iconos ocultos

algunas funciones ya estan hechas, solo es cambiar el icono, pero otras son poner el icono e implementar la accion
    
4. hacer que el zoom de la referencia tambien responda con el scroll del mouse (subir acerca y bajar aleja)

5. hacer que la referencia se pueda arrastrar haciendo clic sostenido mas arrastre

6. poner un modo rapido y modo rendimiento, el modo rapido el reflejo funcionara con 8ms y el modo rendimiento el reflejo funcionara con 20ms