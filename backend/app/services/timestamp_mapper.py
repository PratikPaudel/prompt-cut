from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import bisect
import logging

logger = logging.getLogger(__name__)


@dataclass
class EditAction:
    """Represents a video edit action with timing information."""
    action_type: str  # "cut", "trim", "speed_change"
    start_time: float
    end_time: float
    offset_change: float  # How much this edit changes the timeline
    applied_at: datetime
    parameters: Dict[str, Any] = None


class TimestampMapper:
    """
    Sophisticated timestamp mapping system for video editing.
    
    This class tracks all edits and provides accurate mapping between
    original transcript timestamps and current video timeline.
    """
    
    def __init__(self, original_duration: float):
        self.original_duration = original_duration
        self.current_duration = original_duration
        self.edits: List[EditAction] = []
        self._edit_points: List[Tuple[float, float]] = []  # (time, cumulative_offset)
    
    def add_cut(self, start_time: float, end_time: float) -> None:
        """
        Add a cut operation (remove segment).
        
        Args:
            start_time: Start time of segment to cut
            end_time: End time of segment to cut
        """
        if start_time >= end_time:
            raise ValueError("Start time must be before end time")
        
        if start_time < 0 or end_time > self.original_duration:
            raise ValueError("Cut times must be within original video duration")
        
        cut_duration = end_time - start_time
        
        edit = EditAction(
            action_type="cut",
            start_time=start_time,
            end_time=end_time,
            offset_change=-cut_duration,  # Negative because we're removing time
            applied_at=datetime.now()
        )
        
        self.edits.append(edit)
        self.current_duration -= cut_duration
        self._rebuild_edit_points()
        
        logger.info(f"Added cut: {start_time}s to {end_time}s ({cut_duration}s removed)")
    
    def add_trim(self, start_time: float, end_time: float) -> None:
        """
        Add a trim operation (keep only this segment).
        
        Args:
            start_time: Start time of segment to keep
            end_time: End time of segment to keep
        """
        if start_time >= end_time:
            raise ValueError("Start time must be before end time")
        
        if start_time < 0 or end_time > self.original_duration:
            raise ValueError("Trim times must be within original video duration")
        
        # Clear all existing edits and create new trim
        self.edits.clear()
        
        trim_duration = end_time - start_time
        
        edit = EditAction(
            action_type="trim",
            start_time=start_time,
            end_time=end_time,
            offset_change=trim_duration - self.original_duration,
            applied_at=datetime.now()
        )
        
        self.edits.append(edit)
        self.current_duration = trim_duration
        self._rebuild_edit_points()
        
        logger.info(f"Added trim: keeping {start_time}s to {end_time}s ({trim_duration}s total)")
    
    def add_speed_change(self, start_time: float, end_time: float, speed_factor: float) -> None:
        """
        Add speed change operation.
        
        Args:
            start_time: Start time of segment
            end_time: End time of segment
            speed_factor: Speed multiplier (2.0 = double speed, 0.5 = half speed)
        """
        if start_time >= end_time:
            raise ValueError("Start time must be before end time")
        
        if speed_factor <= 0:
            raise ValueError("Speed factor must be positive")
        
        original_segment_duration = end_time - start_time
        new_segment_duration = original_segment_duration / speed_factor
        offset_change = new_segment_duration - original_segment_duration
        
        edit = EditAction(
            action_type="speed_change",
            start_time=start_time,
            end_time=end_time,
            offset_change=offset_change,
            applied_at=datetime.now(),
            parameters={"speed_factor": speed_factor}
        )
        
        self.edits.append(edit)
        self.current_duration += offset_change
        self._rebuild_edit_points()
        
        logger.info(f"Added speed change: {start_time}s to {end_time}s at {speed_factor}x speed")
    
    def map_original_to_current(self, original_time: float) -> Optional[float]:
        """
        Map original transcript timestamp to current video timeline.
        
        Args:
            original_time: Time in original video
            
        Returns:
            Time in current video, or None if the time was cut out
        """
        if original_time < 0 or original_time > self.original_duration:
            return None
        
        # Handle trim operations first
        trim_edits = [edit for edit in self.edits if edit.action_type == "trim"]
        if trim_edits:
            # If we have trim operations, check if time is within trimmed range
            trim_edit = trim_edits[-1]  # Use latest trim
            if original_time < trim_edit.start_time or original_time > trim_edit.end_time:
                return None  # Time was trimmed out
            
            # Map to trimmed timeline
            return original_time - trim_edit.start_time
        
        # Handle cuts and speed changes
        current_time = original_time
        cumulative_offset = 0.0
        
        for edit in sorted(self.edits, key=lambda e: e.start_time):
            if edit.action_type == "cut":
                if original_time >= edit.end_time:
                    # This cut happened before our time, apply full offset
                    cumulative_offset += edit.offset_change
                elif original_time >= edit.start_time:
                    # Our time is within the cut segment, return None
                    return None
                else:
                    # This cut happens after our time, no effect
                    break
            
            elif edit.action_type == "speed_change":
                if original_time >= edit.end_time:
                    # Speed change happened before our time, apply full offset
                    cumulative_offset += edit.offset_change
                elif original_time >= edit.start_time:
                    # Our time is within the speed change segment
                    segment_progress = (original_time - edit.start_time) / (edit.end_time - edit.start_time)
                    speed_factor = edit.parameters.get("speed_factor", 1.0)
                    
                    # Calculate new position within speed-changed segment
                    original_segment_duration = edit.end_time - edit.start_time
                    new_segment_duration = original_segment_duration / speed_factor
                    new_position_in_segment = segment_progress * new_segment_duration
                    
                    return edit.start_time + cumulative_offset + new_position_in_segment
        
        return current_time + cumulative_offset
    
    def map_current_to_original(self, current_time: float) -> Optional[float]:
        """
        Map current video timeline back to original transcript timestamp.
        
        Args:
            current_time: Time in current video
            
        Returns:
            Time in original video, or None if mapping is not possible
        """
        if current_time < 0 or current_time > self.current_duration:
            return None
        
        # Handle trim operations first
        trim_edits = [edit for edit in self.edits if edit.action_type == "trim"]
        if trim_edits:
            trim_edit = trim_edits[-1]  # Use latest trim
            return trim_edit.start_time + current_time
        
        # For cuts and speed changes, we need to reverse the mapping
        # This is more complex and requires iterating through edit points
        original_time = current_time
        
        # Find the edit point that affects this current time
        for i, (edit_time, cumulative_offset) in enumerate(self._edit_points):
            if current_time <= edit_time + cumulative_offset:
                # This is the relevant edit point
                if i > 0:
                    prev_edit_time, prev_offset = self._edit_points[i - 1]
                    original_time = current_time - prev_offset
                else:
                    original_time = current_time
                break
        else:
            # Current time is after all edit points
            if self._edit_points:
                _, final_offset = self._edit_points[-1]
                original_time = current_time - final_offset
        
        return original_time
    
    def get_current_duration(self) -> float:
        """Get the current duration of the video after all edits."""
        return self.current_duration
    
    def get_all_edits(self) -> List[EditAction]:
        """Get all applied edits in chronological order."""
        return sorted(self.edits, key=lambda e: e.applied_at)
    
    def export_edit_list(self) -> str:
        """
        Export edit operations as FFmpeg filter chain.
        
        Returns:
            FFmpeg filter string for applying all edits
        """
        if not self.edits:
            return ""
        
        # Handle trim operations
        trim_edits = [edit for edit in self.edits if edit.action_type == "trim"]
        if trim_edits:
            trim_edit = trim_edits[-1]
            return f"trim=start={trim_edit.start_time}:end={trim_edit.end_time}"
        
        # Handle cuts and speed changes
        filters = []
        
        # Sort edits by start time
        sorted_edits = sorted(self.edits, key=lambda e: e.start_time)
        
        # Build segment list for cuts
        cut_edits = [edit for edit in sorted_edits if edit.action_type == "cut"]
        if cut_edits:
            segments = []
            last_end = 0.0
            
            for cut in cut_edits:
                if last_end < cut.start_time:
                    segments.append(f"between(t,{last_end},{cut.start_time})")
                last_end = cut.end_time
            
            if last_end < self.original_duration:
                segments.append(f"between(t,{last_end},{self.original_duration})")
            
            if segments:
                filters.append(f"select='{'+'.join(segments)}',setpts=N/FRAME_RATE/TB")
        
        # Add speed changes
        speed_edits = [edit for edit in sorted_edits if edit.action_type == "speed_change"]
        for speed_edit in speed_edits:
            speed_factor = speed_edit.parameters.get("speed_factor", 1.0)
            if speed_factor != 1.0:
                filters.append(f"setpts={1/speed_factor}*PTS")
        
        return ",".join(filters) if filters else ""
    
    def _rebuild_edit_points(self) -> None:
        """Rebuild internal edit points for efficient mapping."""
        self._edit_points.clear()
        
        # Skip if no edits or if we have trim operations
        if not self.edits or any(edit.action_type == "trim" for edit in self.edits):
            return
        
        # Build cumulative offset points
        cumulative_offset = 0.0
        
        for edit in sorted(self.edits, key=lambda e: e.start_time):
            if edit.action_type in ["cut", "speed_change"]:
                self._edit_points.append((edit.start_time, cumulative_offset))
                cumulative_offset += edit.offset_change
                self._edit_points.append((edit.end_time, cumulative_offset))
    
    def validate_edit(self, start_time: float, end_time: float, action_type: str) -> bool:
        """
        Validate if an edit operation is valid given current state.
        
        Args:
            start_time: Start time of proposed edit
            end_time: End time of proposed edit
            action_type: Type of edit operation
            
        Returns:
            True if edit is valid, False otherwise
        """
        if start_time >= end_time:
            return False
        
        if start_time < 0 or end_time > self.original_duration:
            return False
        
        # Check for overlapping cuts
        if action_type == "cut":
            for edit in self.edits:
                if edit.action_type == "cut":
                    # Check for overlap
                    if not (end_time <= edit.start_time or start_time >= edit.end_time):
                        return False
        
        return True
    
    def undo_last_edit(self) -> bool:
        """
        Undo the most recent edit operation.
        
        Returns:
            True if an edit was undone, False if no edits to undo
        """
        if not self.edits:
            return False
        
        # Remove the most recent edit
        last_edit = self.edits.pop()
        
        # Recalculate current duration
        self.current_duration = self.original_duration
        for edit in self.edits:
            self.current_duration += edit.offset_change
        
        self._rebuild_edit_points()
        
        logger.info(f"Undid edit: {last_edit.action_type} at {last_edit.start_time}s")
        return True
    
    def get_segments_for_export(self) -> List[Tuple[float, float]]:
        """
        Get video segments that should be included in final export.
        
        Returns:
            List of (start_time, end_time) tuples for segments to keep
        """
        # Handle trim operations
        trim_edits = [edit for edit in self.edits if edit.action_type == "trim"]
        if trim_edits:
            trim_edit = trim_edits[-1]
            return [(trim_edit.start_time, trim_edit.end_time)]
        
        # Handle cuts - return segments between cuts
        cut_edits = sorted([edit for edit in self.edits if edit.action_type == "cut"], 
                          key=lambda e: e.start_time)
        
        if not cut_edits:
            return [(0.0, self.original_duration)]
        
        segments = []
        last_end = 0.0
        
        for cut in cut_edits:
            if last_end < cut.start_time:
                segments.append((last_end, cut.start_time))
            last_end = cut.end_time
        
        if last_end < self.original_duration:
            segments.append((last_end, self.original_duration))
        
        return segments
