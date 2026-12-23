"""Reference recipe catalogue and build/export adapter."""

RECIPES = {}


def recipe_plan(name, *, height=None, colour=None, accent=None):
    raise ValueError(f'No bundled reference recipe: {name}')


def generate_recipe(name, destination):
    """CLI for a named reference recipe."""
    import argparse
    from pathlib import Path
    from .common import get_parts, atomic_write, dumps, library_path
    from .builder import build_plan
    from .geometry import analyze_geometry
    from .external import render, compare_bom
    if name not in RECIPES:
        raise ValueError(f'No bundled reference recipe: {name}')
    parser=argparse.ArgumentParser(description=RECIPES[name]['description'])
    parser.add_argument('--height',type=int)
    parser.add_argument('--colour',type=int)
    parser.add_argument('--accent',type=int)
    parser.add_argument('--outdir',type=Path,default=Path(destination))
    parser.add_argument('--render',action='store_true')
    args=parser.parse_args()
    parts=get_parts()
    plan=recipe_plan(name,height=args.height,colour=args.colour,accent=args.accent)
    text,model,diagnostics=build_plan(plan,parts)
    geometry=analyze_geometry(model,parts,detail='summary',contacts='all')
    passed=not any(d['severity']=='error' for d in diagnostics+geometry['diagnostics'])
    report=dict(checks_passed=passed,diagnostics=diagnostics,geometry=geometry)
    if not passed:
        print(dumps(report));return 1
    args.outdir.mkdir(parents=True,exist_ok=True)
    model_path=args.outdir/(name+'.mpd')
    previous=model_path.read_bytes() if model_path.is_file() else None
    atomic_write(args.outdir/'scene.plan.json',dumps(plan)+'\n')
    atomic_write(model_path,text)
    if previous != model_path.read_bytes() or args.render:
        # A previous review belongs to its source and rendered images. Keep no
        # stale preview beside an edited recipe, even when --render is omitted.
        for filename in ['visual-review.json','render.json','renders/leocad-bom.csv',
                         *['renders/'+v+'.png' for v in ['home','front','right','top']]]:
            (args.outdir/filename).unlink(missing_ok=True)
    atomic_write(args.outdir/'validation.json',dumps(report)+'\n')
    if args.render:
        from ldraw import inspect_model
        rendered=render(args.outdir/(name+'.mpd'),library_path(),args.outdir/'renders',views=['home','front','right','top'],bounds=inspect_model(model,parts).bounds)
        comparison=compare_bom(model,parts,args.outdir/'renders/leocad-bom.csv')
        atomic_write(args.outdir/'render.json',dumps(dict(rendered,comparison=comparison))+'\n')
        if not comparison['matches']:return 1
    print(dumps(dict(output=str(args.outdir),checks_passed=passed,placements=geometry['occurrence_count'],optimistic_components=geometry['optimistic_component_count'])))
    return 0
