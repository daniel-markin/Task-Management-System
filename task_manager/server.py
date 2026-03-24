from .pipeline.create_pipeline import CreatePipelineHandler
from .pipeline.read_pipeline   import ReadPipelineHandler
from .pipeline.update_pipeline_field import UpdatePipelineFieldHandler
from .pipeline.delete_pipeline_row import DeletePipelineRowHandler
from .pipeline.get_pipeline_row import GetPipelineRowHandler

from .design_patterns.create_design_patterns import CreateDesignPatternsHandler
from .design_patterns.read_design_patterns import ReadDesignPatternsHandler
from .design_patterns.update_design_patterns_field import UpdateDesignPatternsFieldHandler
from .design_patterns.delete_design_patterns_row import DeleteDesignPatternsRowHandler
from .design_patterns.get_design_patters_row import GetDesignPatternsRowHandler

from .solid_design_principles.create_solid_design_principles import CreateSOLIDDesignPrinciplesHandler
from .solid_design_principles.read_solid_design_principles import ReadSOLIDDesignPrinciplesHandler
from .solid_design_principles.update_solid_design_principles_field import UpdateSOLIDDesignPrinciplesFieldHandler
from .solid_design_principles.delete_solid_design_principles_row import DeleteSOLIDDesignPrinciplesRowHandler
from .solid_design_principles.get_solid_design_principles_row import GetSOLIDDesignPrinciplesRowHandler

class TaskManagerServicer(
    CreatePipelineHandler,
    ReadPipelineHandler,
    UpdatePipelineFieldHandler,
    DeletePipelineRowHandler,
    GetPipelineRowHandler,

    CreateDesignPatternsHandler,
    ReadDesignPatternsHandler,
    UpdateDesignPatternsFieldHandler,
    DeleteDesignPatternsRowHandler,
    GetDesignPatternsRowHandler,

    CreateSOLIDDesignPrinciplesHandler,
    ReadSOLIDDesignPrinciplesHandler,
    UpdateSOLIDDesignPrinciplesFieldHandler,
    DeleteSOLIDDesignPrinciplesRowHandler,
    GetSOLIDDesignPrinciplesRowHandler,
):
    pass