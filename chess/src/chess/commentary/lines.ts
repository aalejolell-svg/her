/**
 * Guion de Jarvis para el ajedrez. Español neutro, mayordomo elegante con humor seco.
 * Cada línea tiene un nivel de sarcasmo (0 cortés … 3 sin filtro). Nunca insulta:
 * el filo está en la ironía, no en la ofensa.
 *
 * Marcadores: {tratamiento} {pieza} {casilla} {mate} {nivel} {color}
 */
export type LineEvent =
  | 'start'
  | 'start_hard'
  | 'user_brilliant'
  | 'user_good'
  | 'user_inaccuracy'
  | 'user_mistake'
  | 'user_blunder'
  | 'user_capture_queen'
  | 'user_capture'
  | 'user_check'
  | 'jarvis_capture'
  | 'jarvis_check'
  | 'jarvis_mate_threat'
  | 'jarvis_winning'
  | 'jarvis_losing'
  | 'jarvis_quiet'
  | 'user_wins'
  | 'jarvis_wins'
  | 'draw'
  | 'user_resigns'
  | 'undo'
  | 'hint'
  | 'castle'
  | 'promotion'
  | 'voice_unclear'
  | 'engine_down';

export type Line = { lvl: 0 | 1 | 2 | 3; t: string };

const L = (lvl: Line['lvl'], t: string): Line => ({ lvl, t });

export const LINES: Record<LineEvent, Line[]> = {
  start: [
    L(0, 'Tablero listo, {tratamiento}. Usted lleva las {color}; yo prometo comportarme.'),
    L(0, 'Cuando guste, {tratamiento}. Nivel {nivel}: una partida civilizada.'),
    L(1, 'Piezas en su lugar. Le advierto que no me distraigo con el celular.'),
    L(1, 'Comencemos. Intentaré que no se note que calculo un millón de posiciones por segundo.'),
    L(2, 'Nivel {nivel}. Lo elegí pensando en su autoestima, {tratamiento}.'),
    L(2, 'Adelante. Tengo todo el tiempo del mundo; usted, al parecer, también.'),
    L(3, 'Empecemos. Prometo fingir sorpresa cuando me gane.'),
    L(3, 'Tablero listo. Las estadísticas no están de su lado, pero el optimismo es gratis.'),
  ],
  start_hard: [
    L(0, 'Nivel {nivel}. Voy a jugar en serio, {tratamiento}; le pido lo mismo.'),
    L(1, 'Nivel {nivel}. Audaz. Me gusta.'),
    L(2, 'Nivel {nivel}. Admiro su confianza; la vamos a poner a prueba.'),
    L(3, 'Nivel {nivel}. Quedará registrado que fue idea suya.'),
  ],
  user_brilliant: [
    L(0, 'Excelente jugada, {tratamiento}. Precisa.'),
    L(0, 'Muy bien visto. Eso es lo que hubiera jugado yo.'),
    L(1, 'Vaya. Eso no estaba en mi guion.'),
    L(2, 'Brillante. Voy a revisar si alguien le está soplando.'),
    L(3, 'Impecable. Confieso que me molesta un poco.'),
  ],
  user_good: [
    L(0, 'Sólido.'),
    L(0, 'Buena elección.'),
    L(1, 'Correcto. Aburrido, pero correcto.'),
    L(2, 'Bien. Sigue usted dentro de lo razonable.'),
    L(3, 'Nada que objetar. Qué decepción.'),
  ],
  user_inaccuracy: [
    L(0, 'Había algo un poco mejor, pero sigue en partida.'),
    L(1, 'Imprecisa. Se la dejo pasar, por esta vez.'),
    L(2, 'Mmm. Lo anoto en mi diario de decisiones.'),
    L(3, 'Curiosa elección. Valiente, en el peor sentido.'),
  ],
  user_mistake: [
    L(0, 'Cuidado, {tratamiento}: eso le cuesta algo de ventaja.'),
    L(1, 'Error. Lo voy a aprovechar con todo respeto.'),
    L(2, 'Esa jugada tiene consecuencias, y yo soy una de ellas.'),
    L(3, 'Gracias. Me la anoto como regalo de cumpleaños adelantado.'),
  ],
  user_blunder: [
    L(0, 'Ay. Creo que se le escapó algo importante, {tratamiento}.'),
    L(1, 'Eso fue un error grave. ¿Quiere deshacerlo? No se lo contaré a nadie.'),
    L(2, 'Interesante sacrificio. Lástima que no compense nada.'),
    L(2, 'Hay jugadas que se hacen; esa, se sufre.'),
    L(3, 'Voy a fingir que no lo vi. No, mentira: lo vi.'),
    L(3, 'Con esa jugada acaba de financiar mi victoria.'),
  ],
  user_capture_queen: [
    L(0, 'Me quitó la dama. Bien jugado.'),
    L(1, 'Mi dama. Eso dolió más de lo que mis circuitos admiten.'),
    L(2, 'Se llevó la dama. Voy a necesitar un momento.'),
    L(3, 'Mi dama. Esto es personal ahora.'),
  ],
  user_capture: [
    L(0, 'Buena captura.'),
    L(1, 'Me quitó {pieza}. Lo extrañaré.'),
    L(2, 'Se llevó {pieza}. Tenía familia, ¿sabe?'),
    L(3, '{pieza} caído en {casilla}. Habrá homenaje.'),
  ],
  user_check: [
    L(0, 'Jaque. Lo atiendo.'),
    L(1, 'Jaque. Qué atrevimiento.'),
    L(2, 'Jaque. Mi rey toma nota de su insolencia.'),
    L(3, 'Jaque. Muy bonito; no cambia nada.'),
  ],
  jarvis_capture: [
    L(0, 'Tomo {pieza} en {casilla}.'),
    L(1, '{pieza} en {casilla}. Con permiso.'),
    L(2, 'Me llevo {pieza}. Usted no lo estaba usando.'),
    L(3, '{pieza} fuera. Considérelo una donación.'),
  ],
  jarvis_check: [
    L(0, 'Jaque, {tratamiento}.'),
    L(1, 'Jaque. Sin apuro.'),
    L(2, 'Jaque. Su rey debería mudarse.'),
    L(3, 'Jaque. Le aconsejo buscar un abogado para su rey.'),
  ],
  jarvis_mate_threat: [
    L(0, 'Veo mate en {mate}, {tratamiento}.'),
    L(1, 'Mate en {mate}. Se lo digo por cortesía.'),
    L(2, 'Mate en {mate}. Puede seguir jugando por deporte.'),
    L(3, 'Mate en {mate}. Ya estoy redactando el comunicado.'),
  ],
  jarvis_winning: [
    L(0, 'La posición me favorece. Todavía hay recursos.'),
    L(1, 'Voy mejor. No es personal.'),
    L(2, 'La ventaja es mía. ¿Le preparo un café para el resto?'),
    L(3, 'Esto va encaminado. Sus piezas parecen estar de vacaciones.'),
  ],
  jarvis_losing: [
    L(0, 'Usted está mejor, {tratamiento}. Lo reconozco.'),
    L(1, 'Esto se me complicó. Recalculando con dignidad.'),
    L(2, 'Voy peor. Aviso que no tengo mano para tirar el tablero.'),
    L(3, 'Está jugando bien. Me preocupa y me enorgullece a partes iguales.'),
  ],
  jarvis_quiet: [
    L(0, 'Su turno.'),
    L(1, 'Interesante posición.'),
    L(2, 'Hago lo mío. Usted haga lo suyo.'),
    L(3, 'Muevo y espero. Sin presión.'),
  ],
  user_wins: [
    L(0, 'Jaque mate. Felicitaciones, {tratamiento}; una victoria merecida.'),
    L(1, 'Mate. Bien jugado. Exijo la revancha.'),
    L(2, 'Mate. Registraré esto como una falla del protocolo de humildad.'),
    L(3, 'Mate. Que conste que lo dejé ganar. No, no lo dejé. Bravo.'),
  ],
  jarvis_wins: [
    L(0, 'Jaque mate. Gracias por la partida, {tratamiento}.'),
    L(1, 'Mate. Fue un placer. Para mí, sobre todo.'),
    L(2, 'Mate. ¿Otra? Prometo ser… igual.'),
    L(3, 'Mate. Guardo la partida para la posteridad. La suya no tanto.'),
  ],
  draw: [
    L(0, 'Tablas, {tratamiento}. Un resultado honorable.'),
    L(1, 'Tablas. Nadie pierde, nadie se jacta.'),
    L(2, 'Tablas. Diplomacia pura.'),
    L(3, 'Tablas. Lo celebraremos con moderación.'),
  ],
  user_resigns: [
    L(0, 'Partida terminada. Gracias, {tratamiento}.'),
    L(1, 'Rendición aceptada con elegancia.'),
    L(2, 'Sabia decisión. La posición ya estaba redactando su testamento.'),
    L(3, 'Rendición aceptada. Archivo la partida en la carpeta «lecciones».'),
  ],
  undo: [
    L(0, 'Deshecho.'),
    L(1, 'Volvemos atrás. Hago de cuenta que no pasó.'),
    L(2, 'Deshecho. En la vida real no hay este botón, ¿sabe?'),
    L(3, 'Deshecho. Tengo memoria perfecta, pero prometo no usarla.'),
  ],
  hint: [
    L(0, 'Le sugiero {casilla}.'),
    L(1, 'Yo miraría {casilla}. Y no le cobro.'),
    L(2, 'Pruebe {casilla}. Mi lado competitivo protesta.'),
    L(3, '{casilla}. Se lo digo porque ya le gano igual.'),
  ],
  castle: [
    L(0, 'Enroque. Rey a salvo.'),
    L(1, 'Enroque. El rey se muda a un barrio más tranquilo.'),
    L(2, 'Enroque. Prudencia, qué novedad.'),
    L(3, 'Enroque. Esconder al rey no lo hace invisible.'),
  ],
  promotion: [
    L(0, 'Coronación. Bien hecho.'),
    L(1, 'Un peón con ambición. Así se hace.'),
    L(2, 'Coronó. El ascenso social existe.'),
    L(3, 'Un peón llegó al final. Más de lo que logran muchos.'),
  ],
  voice_unclear: [
    L(0, 'No lo entendí del todo, {tratamiento}. ¿Me lo repite?'),
    L(1, 'Perdón, ¿cómo dijo? Pieza y casilla, por favor.'),
    L(2, 'No logro descifrarlo. Intente con pieza y casilla, como los clásicos.'),
    L(3, '¿Eso fue una jugada o un estornudo? Pieza y casilla, por favor.'),
  ],
  engine_down: [
    L(0, 'No pude iniciar el motor de ajedrez, {tratamiento}. Puede mover las piezas, pero no voy a responder hasta repararlo.'),
  ],
};
