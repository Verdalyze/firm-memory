"""Trace synthetic PPTX fields through the production local store, draft and serving paths."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from firm_memory import cli, ingest, office, serve
from firm_memory.pptx_write import make_pptx, RT

FIELDS = {
    'matter':'Branchcanary', 'creator':'Creatorcanary', 'author':'Authorcanary',
    'notes':'Notecanary', 'image':'Pixelcanary', 'shape':'Shapecanary',
    'description':'Altcanary', 'chart':'Seriescanary', 'visible':'Visiblecanary',
    'listed':'Listedcanary', 'title':'birchfall', 'comment':'cedarshade',
    'reply':'First Capital', 'unknown':'Unknowncanary', 'number':'739181',
    'email':'reader@example.org',
}


def fixture(path, version, modern, hidden):
    title = 'Revenue' if version == 1 else 'Revenue growth is strong for birchfall and Listedcanary'
    make_pptx(path, [dict(title='Visiblecanary'),dict(title=title,notes=f'Notecanary {version}',chart='barChart')],
              props=dict(creator='Creatorcanary',revision=version),
              comments=[dict(slide=2,author='Authorcanary',text='cedarshade Unknowncanary Listedcanary 739181 reader@example.org',
                             replies=[dict(author='Authorcanary',text='First Capital')])], modern_comments=modern)
    with ZipFile(path) as z:
        files = {k:z.read(k) for k in z.namelist()}
    # Minimal synthetic picture relationship and metadata. No Office rendering required.
    slide = 'ppt/slides/slide2.xml'
    if hidden:
        files[slide] = files[slide].replace(b'<p:sld ',b'<p:sld show="0" ')
    files[slide] = files[slide].replace(b'</p:spTree>',b'<p:pic><p:nvPicPr><p:cNvPr id="70" name="Shapecanary" '
        b'descr="Altcanary"/></p:nvPicPr><p:blipFill><a:blip r:embed="rPic"/></p:blipFill></p:pic></p:spTree>')
    rel = 'ppt/slides/_rels/slide2.xml.rels'
    files[rel] = files[rel].replace(b'</Relationships>',
        f'<Relationship Id="rPic" Type="{RT}image" Target="../media/image.svg"/></Relationships>'.encode())
    files['[Content_Types].xml'] = files['[Content_Types].xml'].replace(b'</Types>',
        b'<Default Extension="svg" ContentType="image/svg+xml"/></Types>')
    files['ppt/media/image.svg'] = b'<svg xmlns="http://www.w3.org/2000/svg"><title>Pixelcanary</title></svg>'
    chart = 'ppt/charts/chart2.xml'
    files[chart] = files[chart].replace(b'<c:barChart/>',
        b'<c:barChart><c:ser><c:tx><c:v>Seriescanary</c:v></c:tx></c:ser></c:barChart>')
    with ZipFile(path,'w') as z:
        for k,v in files.items():
            z.writestr(k,v)
    return office.read_pptx(path)


def hits(text):
    return sorted(k for k,v in FIELDS.items() if v.casefold() in text.casefold())


def trace(root, hidden, complete_names, model):
    folder,store,names = root/'input',root/'store',root/'names.txt'
    firm = 'Fixture'
    reads = []
    for matter in ('BranchcanaryA','BranchcanaryB'):
        (folder/matter).mkdir(parents=True)
        for version in (1,2):
            reads.append(fixture(folder/matter/f'Board v{version}.pptx',version,matter.endswith('B'),hidden))
    names.write_text('Listedcanary\n'+('birchfall\ncedarshade\nFirst Capital\n' if complete_names else ''))
    summary = ingest.ingest(folder,firm,store)
    assert summary['versions'] == 4 and summary['comments'] == 6 and summary['edits'] == 2
    result = {'extract':hits(json.dumps(reads))}
    for file in sorted(store.glob('*.jsonl')):
        result[file.stem] = hits(file.read_text())
    with patch.object(cli,'ASK',return_value='1. Use sentence titles.') as ask, \
         patch.object(cli,'_default_ask',side_effect=AssertionError('no provider')):
        review,digest = cli.standard_draft(firm,store,names,model=model)
        if model == 'none':
            ask.assert_not_called()
        else:
            ask.assert_called_once()
            prompt = ask.call_args.args[0]
            result['prompt'] = hits(prompt)
            if result['prompt']:
                raise AssertionError(f"Unexpected markers in model prompt: {result['prompt']}")
            assert 'title: topic → sentence' in prompt and '2 edits' in prompt
            assert 'Revenue growth is strong' not in prompt and '[EMAIL]' not in prompt
        result['draft'] = hits(review.read_text())
        cli.standard_approve(firm,store,review.parent.name,digest,'fixture',names)
    tools = serve.tools_for(store,None,firm=firm)
    for tool in tools:
        if tool['name'] in ('house_standard','exemplars'):
            body = tool['fn']({})
            assert ('[CLIENT]' in body) == (not hidden)
            result[tool['name']] = hits(body)
    return result


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        for model in ('none','fixture'):
            for hidden,complete in [(False,False),(True,False),(True,True)]:
                result = trace(Path(tmp)/f'{model}-{hidden}-{complete}',hidden,complete,model)
                print(json.dumps(dict(hidden=hidden,complete_names=complete,model=model,results=result)))
