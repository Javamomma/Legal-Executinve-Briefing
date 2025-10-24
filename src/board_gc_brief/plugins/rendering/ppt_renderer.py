"""PowerPoint renderer plugin."""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN

from board_gc_brief.models import Brief
from board_gc_brief.core.interfaces import RendererPlugin


class PowerPointRendererPlugin(RendererPlugin):
    """Renders briefs as PowerPoint presentations."""

    def __init__(
        self,
        slide_title_size: int = 28,
        body_font_size: int = 18
    ):
        """Initialize PowerPoint renderer.
        
        Args:
            slide_title_size: Font size for slide titles (default: 28)
            body_font_size: Font size for body text (default: 18)
        """
        self.slide_title_size = slide_title_size
        self.body_font_size = body_font_size

    async def render(self, brief: Brief, output_path: Path) -> Path:
        """Render brief as PowerPoint presentation.
        
        Creates 3-4 slides:
        1. Title + BLUF + Suggested Ask
        2. Options comparison
        3. Risks with mitigations
        4. IRAC (if present)
        
        Args:
            brief: Brief object to render
            output_path: Path where PPTX file should be saved
            
        Returns:
            Path to the created PowerPoint file
        """
        # Ensure parent directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create presentation
        prs = Presentation()
        prs.slide_width = Inches(10)
        prs.slide_height = Inches(7.5)
        
        # Slide 1: Title + BLUF + Suggested Ask
        self._create_title_slide(prs, brief)
        
        # Slide 2: Options comparison
        self._create_options_slide(prs, brief)
        
        # Slide 3: Risks
        self._create_risks_slide(prs, brief)
        
        # Slide 4: IRAC (if present)
        if brief.irac:
            self._create_irac_slide(prs, brief)
        
        # Save presentation
        prs.save(str(output_path))
        
        return output_path

    def _create_title_slide(self, prs: Presentation, brief: Brief):
        """Create title slide with BLUF and suggested ask."""
        slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout
        
        # Title
        title_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(0.5),
            Inches(9), Inches(1)
        )
        title_frame = title_box.text_frame
        title_frame.text = brief.topic
        title_para = title_frame.paragraphs[0]
        title_para.font.size = Pt(self.slide_title_size)
        title_para.font.bold = True
        
        # BLUF
        bluf_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(2),
            Inches(9), Inches(2.5)
        )
        bluf_frame = bluf_box.text_frame
        bluf_frame.word_wrap = True
        
        # BLUF heading
        p = bluf_frame.paragraphs[0]
        p.text = "BLUF (Bottom Line Up Front)"
        p.font.size = Pt(self.body_font_size)
        p.font.bold = True
        
        # BLUF content
        p = bluf_frame.add_paragraph()
        p.text = brief.bluf
        p.font.size = Pt(self.body_font_size - 2)
        p.space_before = Pt(12)
        
        # Suggested Ask
        ask_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(5),
            Inches(9), Inches(2)
        )
        ask_frame = ask_box.text_frame
        ask_frame.word_wrap = True
        
        # Ask heading
        p = ask_frame.paragraphs[0]
        p.text = "Suggested Ask"
        p.font.size = Pt(self.body_font_size)
        p.font.bold = True
        
        # Ask content
        p = ask_frame.add_paragraph()
        p.text = brief.suggested_ask
        p.font.size = Pt(self.body_font_size - 2)
        p.space_before = Pt(12)

    def _create_options_slide(self, prs: Presentation, brief: Brief):
        """Create options comparison slide."""
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        
        # Title
        title_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(0.5),
            Inches(9), Inches(0.8)
        )
        title_frame = title_box.text_frame
        title_frame.text = "Options"
        title_para = title_frame.paragraphs[0]
        title_para.font.size = Pt(self.slide_title_size)
        title_para.font.bold = True
        
        # Create options content
        y_pos = 1.5
        for idx, option in enumerate(brief.options, 1):
            if y_pos > 6.5:  # Don't overflow slide
                break
                
            option_box = slide.shapes.add_textbox(
                Inches(0.5), Inches(y_pos),
                Inches(9), Inches(2)
            )
            option_frame = option_box.text_frame
            option_frame.word_wrap = True
            
            # Option title
            p = option_frame.paragraphs[0]
            p.text = f"{idx}. {option.title}"
            p.font.size = Pt(self.body_font_size)
            p.font.bold = True
            
            # Description
            p = option_frame.add_paragraph()
            p.text = option.description
            p.font.size = Pt(self.body_font_size - 4)
            p.space_before = Pt(6)
            
            # Pros
            if option.pros:
                p = option_frame.add_paragraph()
                p.text = f"Pros: {', '.join(option.pros[:3])}"  # Limit to 3
                p.font.size = Pt(self.body_font_size - 4)
                p.space_before = Pt(6)
            
            # Cons
            if option.cons:
                p = option_frame.add_paragraph()
                p.text = f"Cons: {', '.join(option.cons[:3])}"  # Limit to 3
                p.font.size = Pt(self.body_font_size - 4)
                
            y_pos += 2.2

    def _create_risks_slide(self, prs: Presentation, brief: Brief):
        """Create risks slide."""
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        
        # Title
        title_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(0.5),
            Inches(9), Inches(0.8)
        )
        title_frame = title_box.text_frame
        title_frame.text = "Risks & Mitigations"
        title_para = title_frame.paragraphs[0]
        title_para.font.size = Pt(self.slide_title_size)
        title_para.font.bold = True
        
        # Create risks content
        y_pos = 1.5
        for idx, risk in enumerate(brief.risks, 1):
            if y_pos > 6.5:
                break
                
            risk_box = slide.shapes.add_textbox(
                Inches(0.5), Inches(y_pos),
                Inches(9), Inches(1.5)
            )
            risk_frame = risk_box.text_frame
            risk_frame.word_wrap = True
            
            # Risk description
            p = risk_frame.paragraphs[0]
            p.text = f"{idx}. {risk.description}"
            p.font.size = Pt(self.body_font_size - 2)
            p.font.bold = True
            
            # Severity
            p = risk_frame.add_paragraph()
            p.text = f"Severity: {risk.severity.title()}"
            p.font.size = Pt(self.body_font_size - 4)
            p.space_before = Pt(6)
            
            # Mitigation
            p = risk_frame.add_paragraph()
            p.text = f"Mitigation: {risk.mitigation}"
            p.font.size = Pt(self.body_font_size - 4)
            p.space_before = Pt(6)
            
            y_pos += 1.8

    def _create_irac_slide(self, prs: Presentation, brief: Brief):
        """Create IRAC legal analysis slide."""
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        
        # Title
        title_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(0.5),
            Inches(9), Inches(0.8)
        )
        title_frame = title_box.text_frame
        title_frame.text = "Legal Analysis (IRAC)"
        title_para = title_frame.paragraphs[0]
        title_para.font.size = Pt(self.slide_title_size)
        title_para.font.bold = True
        
        # IRAC content
        content_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(1.5),
            Inches(9), Inches(5.5)
        )
        content_frame = content_box.text_frame
        content_frame.word_wrap = True
        
        # Issue
        p = content_frame.paragraphs[0]
        p.text = "Issue"
        p.font.size = Pt(self.body_font_size)
        p.font.bold = True
        
        p = content_frame.add_paragraph()
        p.text = brief.irac.issue
        p.font.size = Pt(self.body_font_size - 4)
        p.space_before = Pt(6)
        
        # Rule
        p = content_frame.add_paragraph()
        p.text = "Rule"
        p.font.size = Pt(self.body_font_size)
        p.font.bold = True
        p.space_before = Pt(12)
        
        p = content_frame.add_paragraph()
        p.text = brief.irac.rule
        p.font.size = Pt(self.body_font_size - 4)
        p.space_before = Pt(6)
        
        # Application
        p = content_frame.add_paragraph()
        p.text = "Application"
        p.font.size = Pt(self.body_font_size)
        p.font.bold = True
        p.space_before = Pt(12)
        
        p = content_frame.add_paragraph()
        p.text = brief.irac.application
        p.font.size = Pt(self.body_font_size - 4)
        p.space_before = Pt(6)
        
        # Conclusion
        p = content_frame.add_paragraph()
        p.text = "Conclusion"
        p.font.size = Pt(self.body_font_size)
        p.font.bold = True
        p.space_before = Pt(12)
        
        p = content_frame.add_paragraph()
        p.text = brief.irac.conclusion
        p.font.size = Pt(self.body_font_size - 4)
        p.space_before = Pt(6)
