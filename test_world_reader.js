// Optional independent check using the installed g3dit reader on stdin.
var Reader = Java.type('de.george.g3utils.io.G3FileReaderEx')
var FileUtil = Java.type('de.george.lrentnode.util.FileUtil')
var bytes = new (Java.type('byte[]'))(Number(arguments[0]))
new java.io.DataInputStream(java.lang.System['in']).readFully(bytes)
var archive = FileUtil.openArchive(new Reader(bytes), false)
var item = archive.getEntityByGuid(arguments[1]).get()
print('g3dit',archive.getEntityCount(),item.getName(),item.getWorldPosition(),item.getWorldRotation())
if(arguments[2]==='point'){
    var xyz = item.getWorldPosition()
    if(String(item.getName()) !== 'Guard' || !item.getParent() ||
       Math.abs(xyz.getX()-Number(arguments[3]))>.01 || Math.abs(xyz.getY()-Number(arguments[4]))>.01 ||
       Math.abs(xyz.getZ()-Number(arguments[5]))>.01)
        throw Error('Niespójna kopia punktu rutyny')
}else if(arguments[2]==='static'){
    if(String(item.getName()) !== 'G3_Myrtana_House_Hut_02' || !item.getParent())
        throw Error('Niespójna kopia chaty')
}else{
    var npc = archive.getEntityByName('Hamlar').get()
    print(npc.getName(),npc.getWorldPosition(),npc.getChilds().size(),npc.getWorldTreeBoundary())
    if(String(item.getName()) !== 'It_Apple' || !item.getParent() || npc.getChilds().size() !== 3)
        throw Error('Niespójna hierarchia warstwy')
}
