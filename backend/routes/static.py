from flask import Blueprint, request, make_response, current_app
try:
    from backend.core.models import Story, Universe
except ImportError:
    from core.models import Story, Universe

bp = Blueprint('static_routes', __name__)

@bp.route('/robots.txt')
def robots_txt():
    return current_app.send_static_file('robots.txt')

@bp.route('/sitemap.xml')
def sitemap():
    """Generate sitemap for SEO"""
    # Get all public stories
    stories = Story.query.filter_by(is_locked=False).order_by(Story.created_at.desc()).limit(100).all()
    universes = Universe.query.filter_by(is_public=True).limit(50).all()
    
    sitemap_xml = ['<?xml version="1.0" encoding="UTF-8"?>']
    sitemap_xml.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')
    
    # Main pages
    base_url = request.url_root.rstrip('/')
    main_pages = [
        ('', 1.0, 'daily'),
        ('/explore', 0.9, 'daily'),
        ('/universes', 0.8, 'weekly'),
        ('/stories', 0.8, 'daily'),
    ]
    
    for path, priority, changefreq in main_pages:
        sitemap_xml.append(f'  <url>')
        sitemap_xml.append(f'    <loc>{base_url}{path}</loc>')
        sitemap_xml.append(f'    <changefreq>{changefreq}</changefreq>')
        sitemap_xml.append(f'    <priority>{priority}</priority>')
        sitemap_xml.append(f'  </url>')
    
    # Stories
    for story in stories:
        sitemap_xml.append(f'  <url>')
        sitemap_xml.append(f'    <loc>{base_url}/story/{story.id}</loc>')
        sitemap_xml.append(f'    <lastmod>{story.created_at.strftime("%Y-%m-%d")}</lastmod>')
        sitemap_xml.append(f'    <priority>0.7</priority>')
        sitemap_xml.append(f'  </url>')
        
    # Universes
    for universe in universes:
        sitemap_xml.append(f'  <url>')
        sitemap_xml.append(f'    <loc>{base_url}/universe/{universe.id}</loc>')
        sitemap_xml.append(f'    <lastmod>{universe.created_at.strftime("%Y-%m-%d")}</lastmod>')
        sitemap_xml.append(f'    <priority>0.6</priority>')
        sitemap_xml.append(f'  </url>')
        
    sitemap_xml.append('</urlset>')
    
    response = make_response('\n'.join(sitemap_xml))
    response.headers['Content-Type'] = 'application/xml'
    return response
