// The viewer owns rules and input. This module only paints snapshots.
#include <emscripten.h>
#include <emscripten/html5.h>
#include "raylib.h"
#include "raymath.h"
#include "rlgl.h"

static signed char cells[19*19];
static Model body, stone, shadow;
static Shader surface;
static int kindLoc, sizeLoc;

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
    "uniform vec2 size; uniform int kind;"
    "float hash(float t){return fract(sin(mod(t,4096.)*73.31)*4312.21);}"
    "float noise(float t){return mix(hash(floor(t)),hash(floor(t)+1.),smoothstep(0.,1.,fract(t)));}"
    "void main(){"
    " if(kind==0){"
    "   vec2 q=p.xz*size;"
    "   float u=q.x+.045*sin(q.y*.65+q.x)+.09*sin(q.y*.27+q.x*.8)+p.y*.12;"
    "   if(n.y<.5) u=p.y*size.x*.115+.04*sin(q.x*.74)+.05*noise(q.x*.47);"
    "   float grain=.069*noise(u*7.)+.036*noise(36.*u)+.014*sin(51.*u)+.067*noise(1.7*u);"
    "   vec3 wood=vec3(.99,.78,.46)-vec3(.53,.85,.82)*grain;"
    "   if(n.y<.5) wood*=vec3(.77,.68,.59)*(.93+.07*p.y);"
    "   else {"
    "     vec2 halfGrid=(floor(size)-1.)*.5;"
    "     vec2 d=abs(fract(q+halfGrid+.5)-.5);"
    "     float line=max(min(d.x,d.y),max(abs(q.x)-halfGrid.x,abs(q.y)-halfGrid.y));"
    "     float aa=max(fwidth(q.x),fwidth(q.y))*.5;"
    "     float ink=1.-smoothstep(.021-aa,.021+aa,line);"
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
    "   color=vec4(.15,.06,.02,.65*(1.-smoothstep(.17,.5,length(uv-.5))));"
    " } else {"
    "   vec3 normal=normalize(n*vec3(1.,2.3,1.));"
    "   float diffuse=max(0.,dot(normal,normalize(vec3(-.6,.9,-.6))));"
    "   float highlight=max(0.,dot(normal,normalize(vec3(-.37,1.,-.24))));"
    "   vec3 base=kind>0?vec3(.044,.045,.053)+.145*diffuse:vec3(.69,.66,.61)+.36*diffuse;"
    "   color=vec4(base+.29*pow(highlight,32.)+.09*pow(highlight,7.),1.);"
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

EMSCRIPTEN_KEEPALIVE void render(int w, int h, int pixelsX, int pixelsY, float margin, float tilt) {
    if (w<2 || h<2 || w>19 || h>19) return;
    float width=w-1+2*margin, length=h-1+2*margin;
    float depth=width*.115f, height=length*cosf(tilt)+depth*sinf(tilt);
    Vector3 target={0,-depth/2,0}, eye={0,40*cosf(tilt)-depth/2,40*sinf(tilt)};
    rlViewport(0,0,pixelsX,pixelsY);
    rlSetMatrixProjection(MatrixOrtho(-width/2,width/2,-height/2,height/2,.1,80));
    rlSetMatrixModelview(MatrixLookAt(eye,target,(Vector3){0,0,-1}));
    rlClearColor(0,0,0,0);
    rlClearScreenBuffers();
    SetShaderValue(surface,sizeLoc,(float[]){width,length},SHADER_UNIFORM_VEC2);
    draw(body,target,(Vector3){width,depth,length},0);
    for (int i=0;i<w*h;i++) {
        if (!cells[i]) continue;
        float x=i%w-(w-1)*.5f, z=i/w-(h-1)*.5f;
        draw(shadow,(Vector3){x+.055f,.005f,z+.07f},(Vector3){1.29f,1,1.29f},2);
        draw(stone,(Vector3){x,.185f,z},(Vector3){.475f,.205f,.475f},cells[i]);
    }
}
