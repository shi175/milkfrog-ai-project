extends Control
var motif=0
var color=Color('efadac')
var muted=false
func line(a,b,c,width=1.5):draw_line(a,b,c,width,true)
func path(list,c,w=1.5):draw_polyline(PackedVector2Array(list),c,w,true)
func _draw():
 var c=Color('a7b3a5') if muted else color;var faint=Color(c,.30);var x=24.;var y=27.;var o=Vector2(x,y);draw_arc(o,23,0,TAU,48,Color(c,.35),1.2,true)
 match motif:
  0:
   for ang in [-.91,-.45,0.,.45,.91]:
    var pts=PackedVector2Array();var base=o+Vector2(0,10);for i in 17:
     var t=i/16.;pts.append(base+Vector2(sin(t*PI)*4.8,-t*23).rotated(ang))
    for i in range(16,-1,-1):var t=i/16.;pts.append(base+Vector2(-sin(t*PI)*4.8,-t*23).rotated(ang))
    draw_colored_polygon(pts,Color(c,.48));draw_polyline(pts,c,.8,true)
  1:
   for j in 3:
    var pts=[];for i in 18:pts.append(o+Vector2(i*1.6-14,sin(i*.32+j*.9)*2+j*4+1))
    path(pts,c,1.3)
   path([o+Vector2(-13,-3),o+Vector2(-8,1),o+Vector2(6,1),o+Vector2(13,-6)],c,2);line(o+Vector2(-5,-9),o+Vector2(8,-2),c,2)
  2:
   draw_arc(o+Vector2(2,-1),13,.4,4.75,28,c,2.,true);draw_arc(o+Vector2(7,-7),12,1.2,3.8,25,c,1.3,true)
   for q in [Vector2(9,-10),Vector2(-2,3),Vector2(13,2)]:draw_circle(o+q,1.7,c)
  3:
   draw_arc(o+Vector2(8,-4),8,0,TAU,24,c,2,true);for i in 10:var t=i/11.;draw_circle(o+Vector2(-15+27*t,9-40*t+28*t*t),1.1,c)
 for i in 3:line(Vector2(62,y-5+i*4),Vector2(119+i*13,y-5+i*4),faint,1.)
