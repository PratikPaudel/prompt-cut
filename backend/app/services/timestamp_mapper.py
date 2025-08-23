from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from datetime import datetime
import json

@dataclass
class EditAction:
    action_type: str  # "cut", "trim"
    start_time: float
    end_time: float
    offset_change: float
    applied_at: datetime

class TimestampMapper:
    def __init__(self, original_duration: float):
        self.original_duration = original_duration
        self.current_duration = original_duration
        self.edits: List[EditAction] = []
        self._build_timeline_map()
    
    def _build_timeline_map(self):
        """Build efficient timeline mapping for lookups"""
        self.timeline_segments = []
        current_offset = 0.0
        
        # Sort edits by start time
        sorted_edits = sorted(self.edits, key=lambda x: x.start_time)
        
        for edit in sorted_edits:
            # Add segment before this edit
            if edit.start_time > current_offset:
                self.timeline_segments.append({
                    'original_start': current_offset,
                    'original_end': edit.start_time,
                    'current_start': current_offset,
                    'current_end': edit.start_time
                })
            
            # Update offset for next segment
            current_offset = edit.end_time
        
        # Add final segment
        if current_offset < self.original_duration:
            self.timeline_segments.append({
                'original_start': current_offset,
                'original_end': self.original_duration,
                'current_start': current_offset,
                'current_end': self.current_duration
            })
    
    def add_cut(self, start_time: float, end_time: float):
        """Add a cut operation (remove segment)"""
        if start_time >= end_time or start_time < 0 or end_time > self.original_duration:
            raise ValueError("Invalid cut time range")
        
        # Calculate offset change
        offset_change = end_time - start_time
        
        # Create edit action
        edit = EditAction(
            action_type="cut",
            start_time=start_time,
            end_time=end_time,
            offset_change=offset_change,
            applied_at=datetime.now()
        )
        
        self.edits.append(edit)
        
        # Update current duration
        self.current_duration -= offset_change
        
        # Rebuild timeline map
        self._build_timeline_map()
    
    def add_trim(self, start_time: float, end_time: float):
        """Add a trim operation (keep only segment)"""
        if start_time >= end_time or start_time < 0 or end_time > self.original_duration:
            raise ValueError("Invalid trim time range")
        
        # Calculate offset change
        offset_change = self.original_duration - (end_time - start_time)
        
        # Create edit action
        edit = EditAction(
            action_type="trim",
            start_time=start_time,
            end_time=end_time,
            offset_change=offset_change,
            applied_at=datetime.now()
        )
        
        self.edits.append(edit)
        
        # Update current duration
        self.current_duration = end_time - start_time
        
        # Rebuild timeline map
        self._build_timeline_map()
    
    def map_original_to_current(self, original_time: float) -> float:
        """Map original timestamp to current timeline"""
        if original_time < 0 or original_time > self.original_duration:
            raise ValueError("Original time out of range")
        
        # Find the segment containing this time
        for segment in self.timeline_segments:
            if segment['original_start'] <= original_time <= segment['original_end']:
                # Calculate offset within segment
                segment_offset = original_time - segment['original_start']
                return segment['current_start'] + segment_offset
        
        # If not found in segments, return original time (shouldn't happen)
        return original_time
    
    def map_current_to_original(self, current_time: float) -> float:
        """Map current timestamp back to original timeline"""
        if current_time < 0 or current_time > self.current_duration:
            raise ValueError("Current time out of range")
        
        # Find the segment containing this time
        for segment in self.timeline_segments:
            if segment['current_start'] <= current_time <= segment['current_end']:
                # Calculate offset within segment
                segment_offset = current_time - segment['current_start']
                return segment['original_start'] + segment_offset
        
        # If not found in segments, return current time (shouldn't happen)
        return current_time
    
    def get_current_duration(self) -> float:
        """Get current video duration after all edits"""
        return self.current_duration
    
    def get_all_edits(self) -> List[EditAction]:
        """Get all edit actions in chronological order"""
        return sorted(self.edits, key=lambda x: x.applied_at)
    
    def export_edit_list(self) -> str:
        """Export edit list for FFmpeg filter_complex"""
        if not self.edits:
            return ""
        
        # Sort edits by start time
        sorted_edits = sorted(self.edits, key=lambda x: x.start_time)
        
        filter_parts = []
        input_index = 0
        
        for edit in sorted_edits:
            if edit.action_type == "cut":
                # For cuts, we need to create segments and concatenate
                if input_index == 0:
                    # First segment: 0 to start_time
                    if edit.start_time > 0:
                        filter_parts.append(f"[0:v]trim=start=0:end={edit.start_time},setpts=PTS-STARTPTS[v{input_index}]")
                        filter_parts.append(f"[0:a]atrim=start=0:end={edit.start_time},asetpts=PTS-STARTPTS[a{input_index}]")
                        input_index += 1
                
                # Next segment: end_time to next edit or end
                next_start = edit.end_time
                if input_index < len(sorted_edits):
                    next_edit = sorted_edits[input_index]
                    next_start = min(next_start, next_edit.start_time)
                
                if next_start < self.original_duration:
                    filter_parts.append(f"[0:v]trim=start={edit.end_time}:end={self.original_duration},setpts=PTS-STARTPTS[v{input_index}]")
                    filter_parts.append(f"[0:a]atrim=start={edit.end_time}:end={self.original_duration},asetpts=PTS-STARTPTS[a{input_index}]")
                    input_index += 1
        
        # Concatenate all segments
        if input_index > 1:
            video_inputs = ''.join([f'[v{i}]' for i in range(input_index)])
            audio_inputs = ''.join([f'[a{i}]' for i in range(input_index)])
            filter_parts.append(f"{video_inputs}concat=n={input_index}:v=1:a=0[outv]")
            filter_parts.append(f"{audio_inputs}concat=n={input_index}:v=0:a=1[outa]")
        
        return ';'.join(filter_parts)
    
    def validate_edit(self, start_time: float, end_time: float, action_type: str) -> bool:
        """Validate if an edit operation is valid"""
        if start_time < 0 or end_time > self.original_duration:
            return False
        
        if start_time >= end_time:
            return False
        
        # Check for overlapping edits
        for edit in self.edits:
            if (start_time < edit.end_time and end_time > edit.start_time):
                return False
        
        return True
    
    def get_edit_summary(self) -> Dict[str, Any]:
        """Get summary of all edits"""
        total_cuts = sum(1 for edit in self.edits if edit.action_type == "cut")
        total_trims = sum(1 for edit in self.edits if edit.action_type == "trim")
        total_time_removed = sum(edit.offset_change for edit in self.edits)
        
        return {
            "total_edits": len(self.edits),
            "cuts": total_cuts,
            "trims": total_trims,
            "time_removed": total_time_removed,
            "original_duration": self.original_duration,
            "current_duration": self.current_duration,
            "duration_reduction": total_time_removed / self.original_duration * 100
        }
    
    def undo_last_edit(self) -> Optional[EditAction]:
        """Undo the last edit operation"""
        if not self.edits:
            return None
        
        # Remove last edit
        last_edit = self.edits.pop()
        
        # Recalculate current duration
        if last_edit.action_type == "cut":
            self.current_duration += last_edit.offset_change
        elif last_edit.action_type == "trim":
            self.current_duration = self.original_duration
        
        # Rebuild timeline map
        self._build_timeline_map()
        
        return last_edit
    
    def export_to_json(self) -> str:
        """Export mapper state to JSON"""
        data = {
            "original_duration": self.original_duration,
            "current_duration": self.current_duration,
            "edits": [
                {
                    "action_type": edit.action_type,
                    "start_time": edit.start_time,
                    "end_time": edit.end_time,
                    "offset_change": edit.offset_change,
                    "applied_at": edit.applied_at.isoformat()
                }
                for edit in self.edits
            ]
        }
        return json.dumps(data, indent=2)
    
    @classmethod
    def from_json(cls, json_data: str) -> 'TimestampMapper':
        """Create mapper from JSON data"""
        data = json.loads(json_data)
        mapper = cls(data["original_duration"])
        
        for edit_data in data["edits"]:
            edit = EditAction(
                action_type=edit_data["action_type"],
                start_time=edit_data["start_time"],
                end_time=edit_data["end_time"],
                offset_change=edit_data["offset_change"],
                applied_at=datetime.fromisoformat(edit_data["applied_at"])
            )
            mapper.edits.append(edit)
        
        mapper.current_duration = data["current_duration"]
        mapper._build_timeline_map()
        
        return mapper
