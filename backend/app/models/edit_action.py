from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum

Base = declarative_base()


class EditActionType(str, Enum):
    """Types of edit actions that can be performed."""
    CUT = "cut"              # Remove a segment
    TRIM = "trim"            # Keep only a segment
    FILLER_REMOVAL = "filler_removal"  # Remove filler words
    CAPTION_ADD = "caption_add"        # Add captions
    CAPTION_STYLE = "caption_style"    # Change caption styling
    SPEED_CHANGE = "speed_change"      # Change playback speed
    VOLUME_ADJUST = "volume_adjust"    # Adjust audio volume
    EXPORT = "export"                  # Export in specific format


class EditAction(Base):
    """Edit actions performed on videos."""
    
    __tablename__ = "edit_actions"
    
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("videos.id"), nullable=False, index=True)
    
    # Action details
    action_type = Column(String(50), nullable=False, index=True)
    description = Column(Text, nullable=True)
    
    # Timing information
    start_time = Column(Float, nullable=True)  # start time in seconds
    end_time = Column(Float, nullable=True)    # end time in seconds
    
    # Action parameters (stored as JSON)
    parameters = Column(JSON, nullable=True)
    
    # Processing status
    status = Column(String(50), default="pending")  # pending, processing, completed, failed
    progress = Column(Float, default=0.0)  # 0.0 to 100.0
    
    # Results
    output_path = Column(String(500), nullable=True)  # path to result file
    error_message = Column(Text, nullable=True)
    
    # Metadata
    execution_time = Column(Float, nullable=True)  # seconds taken to execute
    file_size_change = Column(Integer, nullable=True)  # bytes saved/added
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    def __repr__(self):
        return f"<EditAction(id={self.id}, type='{self.action_type}', status='{self.status}')>"
    
    def to_dict(self):
        """Convert model to dictionary for API responses."""
        return {
            "id": self.id,
            "video_id": self.video_id,
            "action_type": self.action_type,
            "description": self.description,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "parameters": self.parameters,
            "status": self.status,
            "progress": self.progress,
            "output_path": self.output_path,
            "error_message": self.error_message,
            "execution_time": self.execution_time,
            "file_size_change": self.file_size_change,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None
        }


class VideoExport(Base):
    """Track video export jobs and their configurations."""
    
    __tablename__ = "video_exports"
    
    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("videos.id"), nullable=False, index=True)
    
    # Export configuration
    format = Column(String(50), nullable=False)  # mp4, mov, webm, etc.
    preset = Column(String(50), nullable=True)   # tiktok, youtube, linkedin, etc.
    resolution = Column(String(20), nullable=True)  # 1920x1080, 1080x1920, etc.
    aspect_ratio = Column(String(10), nullable=True)  # 16:9, 9:16, 1:1
    quality = Column(String(20), nullable=True)  # low, medium, high
    max_duration = Column(Float, nullable=True)  # maximum duration in seconds
    
    # Processing status
    status = Column(String(50), default="pending")  # pending, processing, completed, failed
    progress = Column(Float, default=0.0)  # 0.0 to 100.0
    
    # Results
    output_path = Column(String(500), nullable=True)
    file_size = Column(Integer, nullable=True)  # output file size in bytes
    duration = Column(Float, nullable=True)  # final duration in seconds
    
    # Error handling
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    def __repr__(self):
        return f"<VideoExport(id={self.id}, format='{self.format}', status='{self.status}')>"
    
    def to_dict(self):
        """Convert model to dictionary for API responses."""
        return {
            "id": self.id,
            "video_id": self.video_id,
            "format": self.format,
            "preset": self.preset,
            "resolution": self.resolution,
            "aspect_ratio": self.aspect_ratio,
            "quality": self.quality,
            "max_duration": self.max_duration,
            "status": self.status,
            "progress": self.progress,
            "output_path": self.output_path,
            "file_size": self.file_size,
            "duration": self.duration,
            "error_message": self.error_message,
            "retry_count": self.retry_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None
        }
