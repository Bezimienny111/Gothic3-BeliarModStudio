// Independent check with g3dit and a Studio-generated in-memory CP table.
var Reader = Java.type('de.george.g3utils.io.G3FileReaderEx')
var Classes = Java.type('de.george.lrentnode.util.ClassUtil')
var bytes = new (Java.type('byte[]'))(Number(arguments[0]))
new java.io.DataInputStream(java.lang.System['in']).readFully(bytes)
var reader = new Reader(bytes)
reader.seek(10)
var end = reader.readInt()
reader.readStringtable(end+4)
reader.seek(16)
var count = reader.readInt()
var found = 0
for(var i=0;i<count;i++){
    var info = Classes.readSubClass(reader)
    if(String(info.getClassName()) !== 'gCInfo_PS')throw Error('Invalid class')
    var name=String(info.property('Name'))
    if(name===String(arguments[1])){
        if(String(info.property('Owner'))!=='Hamlar')throw Error('Wrong NPC')
        found++
    }
}
if(reader.position()!==end||found!==1)throw Error('Invalid dialogue table')
print('g3dit',count,'dialogues',arguments[1],'Hamlar')
