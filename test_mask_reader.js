// Optional independent check. Input is a sequence of length-prefixed XSHMAT files.
var FileUtil = Java.type('de.george.lrentnode.util.FileUtil')
var input = new java.io.DataInputStream(java.lang.System['in'])
var results = []
for (var length=input.readInt();length;length=input.readInt()) {
    var data = new (Java.type('byte[]'))(length)
    input.readFully(data)
    try {
        var shader = FileUtil.openMaterial(new java.io.ByteArrayInputStream(data)).getShader()
    } catch (error) {
        var cause = error
        while (cause.getCause && cause.getCause()) cause = cause.getCause()
        if (arguments[0]!=='blend' || !/ClassCastException: .*DefaultClass cannot be cast to .*eCShaderBase/.test(String(cause))) throw error
        results.push(null)
        continue
    }
    if (arguments[0]==='blend') {
        results.push(Number(shader.property('BlendMode').getEnumValue()))
        continue
    }
    if (shader.property('BlendMode').getEnumValue()!==1) throw Error('Expected Masked')
    if (shader.getColorSrcOpacity && shader.getColorSrcOpacity().getGuid().isValid()) throw Error('Separate opacity')
    var diffuse = shader.getColorSrcDiffuse()
    if (!diffuse.getGuid().isValid() || diffuse.getColorComponent()!==0) throw Error('Invalid Diffuse input')
    var node = shader.getElement(diffuse.getGuid()).get()
    results.push([String(node.property('ImageFilePath').getString()),Number(String(shader.property('MaskReference')))&255])
}
print(JSON.stringify(results))
