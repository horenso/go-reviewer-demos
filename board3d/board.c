// The viewer owns rules and input. This module only paints snapshots.
#include <emscripten.h>
#include <emscripten/html5.h>
#include "raylib.h"
#include "raymath.h"
#include "rlgl.h"

static signed char cells[19*19];
static Model body, stone, shadow;
static Shader surface;
static int kindLoc, sizeLoc, lightLoc;

static const char *vertex =
    "#version 300 es\n"
    "in vec3 vertexPosition, vertexNormal; in vec2 vertexTexCoord; out vec2 uv;"
    "uniform mat4 mvp;"
    "out vec3 p, n;"
    "void main(){uv=vertexTexCoord; p=vertexPosition; n=vertexNormal; gl_Position=mvp*vec4(p,1.);}";

// Model-space shading keeps the grain attached to the block and the ink
// antialiased independently of board size.
static const char *fragment =
    "#version 300 es\n"
    "precision highp float; in vec2 uv; in vec3 p,n; out vec4 color;"
    "uniform vec2 size; uniform vec2 turn; uniform int kind;"
    "float hash(float t){return fract(sin(mod(t,4096.)*73.31)*4312.21);}"
    "float noise(float t){return mix(hash(floor(t)),hash(floor(t)+1.),smoothstep(0.,1.,fract(t)));}"
    "void main(){"
    " mat2 rot=mat2(turn.x,turn.y,-turn.y,turn.x);"
    " if(kind==3){"
    "   vec2 q=(uv-.5)*100.;"
    "   vec2 t=rot*q;"
    "   float u=t.x+.06*sin(t.y*.6+t.x*.3)+.018*noise(t.y);"
    "   float seam=smoothstep(.47,.5,abs(fract(u*.31)-.5));"
    "   float grain=.14*noise(u*12.)+.09*noise(u*41.)+.08*noise(u*2.)-.11*seam;"
    "   vec2 edge=max(abs(q)-size*.5,0.);"
    "   float shade=.29+.71*smoothstep(0.,1.4,length(edge));"
    "   color=vec4((vec3(.17,.145,.12)+grain+.058*(noise(81.*t.y+noise(43.*t.x)*74.)-.5))*shade,1.);"
    " } else if(kind==0){"
    "   vec2 q=p.xz*size;"
    "   float u=q.x+.07*sin(q.y*.48+q.x*.7)+.03*sin(q.y*.91+q.x)+.009*noise(q.y);"
    "   if(n.y<.5) u=p.y*size.x*.1+.04*sin(q.x*.74)+.05*noise(q.x*.47);"
    "   float grain=.10*noise(u*7.)+.084*noise(36.*u)+.025*sin(51.*u)+.082*noise(1.7*u);"
    "   vec3 wood=vec3(.949,.652,.218)-vec3(.84,.89,.53)*grain;"
    "   if(n.y<.5) wood*=vec3(.56,.47,.42)*(.91+.14*p.y);"
    "   else {"
    "     vec2 t=rot*p.xz;"
    "     wood+=vec3(.08,.14,.23)*smoothstep(.15,.55,-t.x+.28*t.y);"
    "     wood+=.095*smoothstep(.494,.5,max(abs(p.x),abs(p.z)));"
    "     vec2 halfGrid=(floor(size)-1.)*.5;"
    "     vec2 d=abs(fract(q+halfGrid+.5)-.5);"
    "     float line=max(min(d.x,d.y),max(abs(q.x)-halfGrid.x,abs(q.y)-halfGrid.y));"
    "     float aa=max(.023,max(fwidth(q.x),fwidth(q.y))*.75);"
    "     float ink=1.-smoothstep(.025-aa,.025+aa,line);"
    "     float mid=halfGrid.x;"
    "     vec2 a=abs(q);"
    "     if(size.x==size.y && (mid>8.9 || abs(mid-6.)<.01 || abs(mid-4.)<.01)){"
    "       vec2 corner=abs(a-(mid-(mid<5.?2.:3.)));"
    "       float star=mid>8.9?length(min(a,corner)):min(length(a),length(corner));"
    "       ink=max(ink,1.-smoothstep(.091-aa,.091+aa,star));"
    "     }"
    "     wood=mix(wood,vec3(.19,.12,.064),ink);"
    "   }"
    "   color=vec4(wood,1.);"
    " } else if(kind==2){"
    "   float r=length(uv-.5);"
    "   color=vec4(.068,.038,.018,.82*(1.-smoothstep(.145,.50,r)));"
    " } else {"
    "   vec3 normal=normalize(n*vec3(1.,2.15,1.));"
    "   normal.xz=rot*normal.xz;"
    "   float diffuse=max(0.,dot(normal,normalize(vec3(-.92,.76,-.22))));"
    "   float highlight=max(0.,dot(normal,normalize(vec3(-.66,1.,.04))));"
    "   float rim=smoothstep(-.2,.88,normal.y);"
    "   vec3 black=vec3(.022,.026,.032)+vec3(.065,.092,.121)*diffuse+.024*rim;"
    "   vec3 white=vec3(.63,.62,.58)+vec3(.18,.22,.26)*rim+.16*diffuse;"
    "   vec3 spec=vec3(.76,.89,1.)*(.105*pow(highlight,12.)+.07*pow(highlight,44.));"
    "   color=vec4((kind>0?black:white)+spec,1.);"
    " }"
    "}";

static Model model(Mesh mesh) {
    Model result = LoadModelFromMesh(mesh);
    result.materials[0].shader = surface;
    return result;
}

EMSCRIPTEN_KEEPALIVE signed char *initialize(void) {
    // Use rlgl directly so GLFW doesn't install document-wide input handlers.
    EmscriptenWebGLContextAttributes attrs;
    emscripten_webgl_init_context_attributes(&attrs);
    attrs.majorVersion = 2;
    attrs.preserveDrawingBuffer = true;
    EMSCRIPTEN_WEBGL_CONTEXT_HANDLE ctx = emscripten_webgl_create_context("#goban", &attrs);
    if (ctx <= 0 || emscripten_webgl_make_context_current(ctx) != EMSCRIPTEN_RESULT_SUCCESS) return NULL;
    SetTraceLogLevel(LOG_WARNING);
    rlglInit(1,1);
    rlEnableDepthTest();
    surface = LoadShaderFromMemory(vertex,fragment);
    if (!surface.id || surface.id == rlGetShaderIdDefault()) return NULL;
    kindLoc = GetShaderLocation(surface,"kind");
    lightLoc = GetShaderLocation(surface,"turn");
    sizeLoc = GetShaderLocation(surface,"size");
    body = model(GenMeshCube(1,1,1));
    stone = model(GenMeshSphere(1,16,24));
    shadow = model(GenMeshPlane(1,1,1,1));
    return cells;
}

static void draw(Model m, Vector3 pos, Vector3 scale, int kind) {
    SetShaderValue(surface,kindLoc,&kind,SHADER_UNIFORM_INT);
    DrawModelEx(m,pos,(Vector3){0,1,0},0,scale,WHITE);
}

EMSCRIPTEN_KEEPALIVE void render(int w, int h, int pixelsX, int pixelsY, float margin, float tilt,
                                float angle, float distance, float depth, float span,
                                float height, float origin) {
    if (w<2 || h<2 || w>19 || h>19) return;
    float width=w-1+2*margin, length=h-1+2*margin;
    Vector3 eye={0,distance*cosf(tilt),distance*sinf(tilt)};
    Matrix view=MatrixLookAt(eye,(Vector3){0},(Vector3){0,0,-1});
    rlViewport(0,0,pixelsX,pixelsY);
    rlSetMatrixProjection(MatrixFrustum(-span/(2*distance),span/(2*distance),
                          (origin-height)/distance,origin/distance,1,120));
    rlSetMatrixModelview(MatrixMultiply(MatrixRotateY(-angle),view));
    rlClearColor(0,0,0,0);
    rlClearScreenBuffers();
    SetShaderValue(surface,sizeLoc,(float[]){width,length},SHADER_UNIFORM_VEC2);
    float c=cosf(angle), s=sinf(angle);
    SetShaderValue(surface,lightLoc,(float[]){c,s},SHADER_UNIFORM_VEC2);
    draw(shadow,(Vector3){0,-depth-.002f,0},(Vector3){100,1,100},3);
    draw(body,(Vector3){0,-depth/2,0},(Vector3){width,depth,length},0);
    for (int i=0;i<w*h;i++) {
        if (!cells[i]) continue;
        float x=i%w-(w-1)*.5f, z=i/w-(h-1)*.5f;
        draw(shadow,(Vector3){x+.14f*c+.055f*s,.005f,z+.055f*c-.14f*s},(Vector3){1.56f,1,1.56f},2);
        draw(stone,(Vector3){x,.185f,z},(Vector3){.485f,.212f,.485f},cells[i]);
    }
}
