extends RefCounted
## Decorative pieces are batched through PondKit; only the real bridge has physics.
static func post(kit, p: Vector3, height: float, hue: String) -> void:
    kit.put('cyl', p + Vector3.UP * height * .48, Vector3(.13,height,.13),'6d5141')
    kit.put('cyl', p + Vector3.UP * height, Vector3(.48,.11,.48),'745642')
    kit.put('ell', p + Vector3.UP * (height+.24), Vector3(.37,.48,.37),hue)
    kit.put('cone', p + Vector3.UP * (height+.54), Vector3(.54,.22,.54),'465950')

static func footbridge(kit, host: Node3D, a: Vector3, b: Vector3) -> void:
    # a/b denote the walkable top surface. One continuous collider avoids cracks between slats.
    var axis := (b-a).normalized()
    var right := Vector3.UP.cross(axis).normalized()
    var up := axis.cross(right).normalized()
    var basis := Basis(right,up,axis)
    var body = kit.solid(host,(a+b)*.5-up*.095,Vector3(1.86,.19,a.distance_to(b)+.28))
    body.name = 'LotusReturnBridge'
    body.basis = basis
    var count := ceili(a.distance_to(b)/.42)
    for i in count:
        var at := a.lerp(b,(i+.5)/count)
        kit.put('box',at-up*.045,Vector3(1.96,.09,a.distance_to(b)/count-.024),'aa7954' if i%4 else 'ca9c64',basis.get_euler())
    for side in [-1,1]:
        kit.put('box',(a+b)*.5+right*side*.94+Vector3.UP*.43,Vector3(.06,.07,a.distance_to(b)),'896a45',basis.get_euler())
        for i in 5:
            var p: Vector3 = a.lerp(b,i/4.)+right*side*.94
            kit.put('cyl',p+Vector3.UP*.22,Vector3(.11,.54,.11),'805c43')
    post(kit,a+right*1.14,1.05,'+ffbf73')
    post(kit,b-right*1.14,1.05,'+ffbf73')

static func reed_blind(kit, p: Vector3, radius: float, seed_value: int) -> void:
    var rng := RandomNumberGenerator.new()
    rng.seed = seed_value
    # Keep two open sight lines into the shelter; sparse stems keep the frog visible.
    for i in 38:
        var angle := i*TAU/38.
        if absf(cos(angle))>.91: continue
        var rr := radius*rng.randf_range(.76,1.08)
        var at := p+Vector3(cos(angle)*rr,0,sin(angle)*rr)
        var h := rng.randf_range(.95,1.7)
        kit.put('cyl',at+Vector3.UP*h*.48,Vector3(.055,h,.055),'769b78')
        kit.put('ell',at+Vector3.UP*h,Vector3(.13,.33,.13),'c8a07b')
        kit.put('ell',at+Vector3(cos(angle)*.14,h*.43,sin(angle)*.14),Vector3(.09,.75,.19),'619582',Vector3(.40,angle,.21))
    for i in 12:
        var a := i*TAU/12.
        kit.put('ell',p+Vector3(cos(a)*radius,.12,sin(a)*radius),Vector3(.23,.08,.23),'!8cd8ad')
    post(kit,p+Vector3(0,0,radius+.35),.76,'+9edbb3')

static func current_gate(kit, center: Vector3, right: Vector3, forward: Vector3, half_width: float) -> void:
    for s in [-1,1]:
        var p: Vector3 = center+right*half_width*s
        kit.put('ell',p+Vector3.UP*.13,Vector3(.68,.27,.68),'528f81')
        post(kit,p,1.50,'+8cdecc')
    var yaw := atan2(right.x,right.z)
    for i in 4:
        var p: Vector3 = center-forward*(1.1+i*.80)+Vector3.UP*.085
        kit.put('box',p,Vector3(.18,.05,.68),'!a4dbbb',Vector3(0,yaw,0))
