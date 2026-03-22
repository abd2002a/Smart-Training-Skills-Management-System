import httpx
import json
import os
import re
from typing import Dict, Any, List, Optional
from sqlmodel import Session, select
from app.core.config import settings
from app.models.employee import Employee
from app.models.training import Training, TrainingSkill
from app.models.job import Job
from app.models.skill import Skill

class AIService:
    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL
        self.model = settings.OLLAMA_MODEL
    
    async def _call_ollama(self, prompt: str) -> str:
        """Call Ollama API to get AI response. Thinking/reasoning disabled for faster direct output."""
        async def _do_request(use_think: bool) -> tuple[int, str]:
            # 5 min timeout: first load or slow hardware can take long
            async with httpx.AsyncClient(timeout=300.0) as client:
                payload = {
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.1, "top_p": 0.9}
                }
                if use_think:
                    payload["think"] = False
                response = await client.post(f"{self.base_url}/api/generate", json=payload)
                return response.status_code, response.text

        try:
            status, text = await _do_request(use_think=True)
            if status == 400 and "think" in text.lower():
                # Retry without "think" for Ollama versions that don't support it
                print("[Ollama] Retrying without 'think' parameter...")
                status, text = await _do_request(use_think=False)
            if status != 200:
                print(f"[Ollama] API error: status={status}, body={text[:500]}")
                return "FALLBACK_MODE"
            result = json.loads(text)
            return result.get("response", "")
        except httpx.ConnectError as e:
            print(f"[Ollama] Connection failed. Is Ollama running at {self.base_url}? Error: {e}")
            return "FALLBACK_MODE"
        except httpx.TimeoutException as e:
            print(f"[Ollama] Request timeout (model may be slow). Error: {e}")
            return "FALLBACK_MODE"
        except Exception as e:
            print(f"[Ollama] Error: {type(e).__name__}: {e}")
            return "FALLBACK_MODE"
    
    def _extract_from_skills_sections(self, cv_content: str) -> List[Dict[str, Any]]:
        """Extract skills specifically from dedicated skills sections in CV."""
        skills_found = []
        cv_lower = cv_content.lower()
        
        # Common section headers for skills in ATS format
        skills_headers = [
            "skills:", "technical skills:", "key skills:", "core competencies:",
            "expertise:", "proficiencies:", "abilities:", "capabilities:",
            "competencies:", "strengths:", "specialties:",
            "professional skills:", "technical expertise:", "skill set:",
            "core skills:", "relevant skills:", "additional skills:"
        ]
        
        # Find skills sections
        for header in skills_headers:
            if header in cv_lower:
                # Find the start of the skills section
                start_pos = cv_lower.find(header) + len(header)
                
                # Find the end (next section header or end of content)
                next_sections = [
                    "\n\n",  # Double newline
                    "\nexperience", "\nwork experience", "\nemployment",
                    "\neducation", "\nprojects", "\nachievements",
                    "\ncertifications", "\nsummary", "\nobjective"
                ]
                
                end_pos = len(cv_content)
                for section in next_sections:
                    section_pos = cv_lower.find(section, start_pos)
                    if section_pos != -1 and section_pos < end_pos:
                        end_pos = section_pos
                
                # Extract skills section content
                skills_section = cv_content[start_pos:end_pos].strip()
                
                # Extract individual skills from the section
                section_skills = self._parse_skills_from_text(skills_section)
                skills_found.extend(section_skills)
        
        return skills_found
    
    def _parse_skills_from_text(self, text: str) -> List[Dict[str, Any]]:
        """Parse individual skills from text content."""
        skills = []
        import re
        
        # Split by lines first to handle bullet points better
        lines = text.split('\n')
        
        # Common skill-related words to validate skills
        skill_keywords = {
            'programming', 'development', 'coding', 'software', 'web', 'mobile', 'database',
            'framework', 'library', 'tool', 'platform', 'language', 'scripting', 'api',
            'frontend', 'backend', 'fullstack', 'devops', 'cloud', 'testing', 'debugging',
            'deployment', 'version', 'control', 'git', 'docker', 'kubernetes', 'aws', 'azure',
            'gcp', 'sql', 'nosql', 'mongodb', 'postgresql', 'mysql', 'redis', 'nginx', 'apache',
            'react', 'angular', 'vue', 'node', 'express', 'django', 'flask', 'spring', 'laravel',
            'python', 'javascript', 'java', 'c++', 'c#', 'go', 'rust', 'php', 'ruby', 'swift',
            'kotlin', 'typescript', 'html', 'css', 'sass', 'bootstrap', 'jquery', 'ajax',
            'machine', 'learning', 'ai', 'artificial', 'data', 'analytics', 'visualization',
            'security', 'encryption', 'authentication', 'authorization', 'networking',
            'linux', 'unix', 'windows', 'macos', 'bash', 'shell', 'script', 'automation'
        }
        
        for line in lines:
            line = line.strip()
            if line and len(line) > 2:
                # Remove bullet points and other markers
                clean_line = re.sub(r'^[•\-\*\d+\.\s]+', '', line)
                clean_line = clean_line.strip()
                
                if clean_line and len(clean_line) > 2:
                    # Extract skill name (before parentheses/colon)
                    skill_match = re.match(r'^([^:(]+?)(?:\s*[:(]|$)', clean_line)
                    if skill_match:
                        skill_name = skill_match.group(1).strip()
                        if skill_name and len(skill_name) > 1:
                            # Validate that this is likely a real skill
                            skill_words = set(skill_name.lower().split())
                            # Exclude common non-skill words and phrases
                            exclude_words = {
                                'experience', 'present', 'years', 'senior', 'developer', 'company', 'tech',
                                'led', 'developed', 'built', 'implemented', 'optimized', 'mentored', 'conducted',
                                'worked', 'helped', 'assisted', 'collaborated', 'team', 'project', 'client'
                            }
                            # Only accept if it's a known skill keyword or very short (likely acronym)
                            # and doesn't contain excluded words
                            if ((skill_words & skill_keywords) or len(skill_name) <= 8) and not (skill_words & exclude_words):
                                # Determine skill level from the original line
                                level = self._determine_skill_level(clean_line)
                                
                                skills.append({
                                    "name": skill_name.title(),
                                    "level": level
                                })
        
        return skills
    
    def _determine_skill_level(self, skill_text: str) -> int:
        """Determine skill level from text indicators."""
        text_lower = skill_text.lower()
        
        # Check for level indicators in parentheses first (higher priority)
        import re
        paren_match = re.search(r'\(([^)]+)\)', skill_text)
        if paren_match:
            paren_content = paren_match.group(1).lower()
            if any(word in paren_content for word in ['expert', 'master', 'guru', 'specialist', 'architect']):
                return 5
            elif any(word in paren_content for word in ['advanced', 'senior', 'lead', 'principal']):
                return 4
            elif any(word in paren_content for word in ['proficient', 'intermediate', 'skilled', 'competent']):
                return 3
            elif any(word in paren_content for word in ['basic', 'novice', 'entry', 'fundamental']):
                return 1
        
        # Check for level indicators in the text
        if any(word in text_lower for word in ['expert', 'master', 'guru', 'specialist', 'architect']):
            return 5
        elif any(word in text_lower for word in ['advanced', 'senior', 'lead', 'principal']):
            return 4
        elif any(word in text_lower for word in ['proficient', 'intermediate', 'skilled', 'competent']):
            return 3
        elif any(word in text_lower for word in ['basic', 'novice', 'entry', 'fundamental']):
            return 1
        else:
            return 2  # Default intermediate level
    
    def _skill_appears_in_cv(self, skill_name: str, cv_content: str) -> bool:
        """Check if a skill name (or its key part) appears in the CV text to avoid hallucinations."""
        if not cv_content or not skill_name:
            return False
        cv_lower = cv_content.lower()
        name_clean = skill_name.lower().replace(".", " ").replace("-", " ").strip()
        # Full name as substring
        if name_clean in cv_lower:
            return True
        # Key words (length > 2) must appear - e.g. "Machine Learning" -> "machine" or "learning"
        words = [w for w in name_clean.split() if len(w) > 2]
        return any(w in cv_lower for w in words) if words else (name_clean[:4] in cv_lower)

    async def _extract_skills_with_ollama(self, cv_content: str) -> List[Dict[str, Any]]:
        """Use Ollama AI to extract skills from ATS-format CVs. Only skills explicitly in CV."""
        try:
            prompt = f"""You are a strict CV skill analyzer. Extract skills from the CV and rate each one INDEPENDENTLY.

STRICT LEVEL RULES - be conservative, default to LOW levels:
- Level 1: Skill only listed/mentioned briefly, or "basic", "beginner", "learning", or less than 1 year
- Level 2: Used in 1-2 projects, or 1-2 years experience, or "working knowledge"  
- Level 3: Used professionally 3-4 years, or "proficient", "skilled", or has a certification
- Level 4: 5+ years experience, or "advanced", "senior", "lead", or led teams using this skill
- Level 5: ONLY if CV says "expert", "master", "guru", or 8+ years dedicated experience

IMPORTANT: Most skills should be level 1-3. Level 4-5 is RARE. Each skill MUST have its OWN level.

Example output for a CV mentioning "10 years Python, used React in one project, AWS certified, learning Docker":
[{{"name":"Python","level":4,"category":"Programming"}},{{"name":"React","level":2,"category":"Web"}},{{"name":"AWS","level":3,"category":"Cloud"}},{{"name":"Docker","level":1,"category":"DevOps"}}]

Now analyze this CV:
{cv_content[:3000]}

Return ONLY a JSON array. Each skill needs "name", "level" (1-5), "category".
Do NOT invent skills not in the CV."""
            
            response = await self._call_ollama(prompt)
            
            if response == "FALLBACK_MODE":
                return "FALLBACK_MODE"
            
            # Parse the JSON response
            import json
            import re
            
            # Extract JSON from response
            json_match = re.search(r'\[.*\]', response, re.DOTALL)
            if json_match:
                skills_json = json_match.group(0)
                try:
                    skills = json.loads(skills_json)
                except json.JSONDecodeError as e:
                    print(f"[Ollama] Invalid JSON from model: {e}. Response snippet: {response[:400]}...")
                    return "FALLBACK_MODE"
                # Validate, filter hallucinated skills, and format
                valid_skills = []
                for skill in skills:
                    if not isinstance(skill, dict) or "name" not in skill or "level" not in skill:
                        continue
                    name = skill["name"].strip()
                    if not self._skill_appears_in_cv(name, cv_content):
                        continue  # Skip skills not found in CV (anti-hallucination)
                    level = min(5, max(1, int(skill.get("level", 1))))
                    valid_skills.append({
                        "name": name,
                        "level": level,
                        "category": skill.get("category", "General")
                    })
                print(f"[Ollama] Extracted {len(valid_skills)} skills: {[(s['name'], s['level']) for s in valid_skills]}")
                return valid_skills
            else:
                print(f"[Ollama] Response is not a JSON array. Snippet: {response[:500]}...")
                return "FALLBACK_MODE"
                
        except Exception as e:
            print(f"[Ollama] Skill extraction error: {type(e).__name__}: {e}")
            return "FALLBACK_MODE"
    
    def _extract_skills_pattern_based(self, cv_content: str) -> List[Dict[str, Any]]:
        """Extract skills using advanced pattern matching when AI is unavailable."""
        skills_found = []
        
        # First, extract skills from dedicated "skills" sections
        skills_section_skills = self._extract_from_skills_sections(cv_content)
        skills_found.extend(skills_section_skills)
        
        # If we found skills in dedicated sections, return those
        if skills_section_skills:
            print(f"Found {len(skills_section_skills)} skills from dedicated sections")
            return skills_section_skills
        
        # Enhanced skill extraction from actual CV content
        cv_lower = cv_content.lower()
        
        # Programming languages and frameworks mentioned in the actual CV
        actual_skills = [
            # CNC/Manufacturing Skills
            ('cnc programming', ['cnc programming', 'cnc programmer', 'cnc machine programming']),
            ('cnc set-up', ['cnc set-up', 'cnc setup', 'machine setup']),
            ('cam software', ['cam software', 'computer aided manufacturing', 'mastercam', 'autocad cam']),
            ('3d cad modelling', ['3d cad modelling', '3d cad', 'solidworks', 'autocad', 'catia', 'inventor']),
            ('cmm software', ['cmm software', 'coordinate measuring machine', 'precision measuring']),
            ('quality control', ['quality control', 'quality assurance', 'qc', 'inspection']),
            ('mastercam', ['mastercam']),
            ('solidworks', ['solidworks']),
            ('autocad', ['autocad']),
            
            # Management and Process Skills
            ('strategic planning', ['strategic planning', 'strategic']),
            ('continuous improvement', ['continuous improvement', 'process improvement']),
            ('team leadership', ['team leadership', 'team lead', 'led team', 'mentored']),
            ('process optimization', ['process optimization', 'optimisation', 'optimization']),
            ('cost management', ['cost management', 'cost reduction', 'cost down']),
            ('project management', ['project management', 'managed projects']),
            ('mentoring', ['mentoring', 'mentored', 'mentor']),
            ('process refinement', ['process refinement', 'process improvement']),
            
            # Python ecosystem
            ('python', ['python', 'python3', 'python programming']),
            ('scipy', ['scipy']),
            ('numpy', ['numpy']),
            ('matplotlib', ['matplotlib']),
            ('pandas', ['pandas']),
            ('django', ['django']),
            ('flask', ['flask']),
            ('fastapi', ['fastapi']),
            ('jupyter', ['jupyter', 'jupyter notebook']),
            
            # Databases
            ('sql', ['sql']),
            ('mysql', ['mysql']),
            ('postgresql', ['postgresql', 'postgres']),
            ('mongodb', ['mongodb', 'mongo']),
            ('cassandra', ['cassandra']),
            ('redis', ['redis']),
            ('elasticsearch', ['elasticsearch']),
            
            # Cloud and DevOps
            ('aws', ['aws', 'amazon web services', 'ec2', 's3', 'lambda', 'cloudformation', 'ec2', 'rds', 'cloudwatch']),
            ('azure', ['azure', 'microsoft azure', 'azure devops']),
            ('gcp', ['gcp', 'google cloud', 'google cloud platform']),
            ('spark', ['spark', 'apache spark']),
            ('hadoop', ['hadoop']),
            ('etl', ['etl', 'extract transform load']),
            ('docker', ['docker', 'containerization', 'docker container']),
            ('kubernetes', ['kubernetes', 'k8s', 'kubernetes cluster']),
            
            # Development tools
            ('git', ['git', 'github', 'gitlab', 'bitbucket', 'version control']),
            ('svn', ['svn', 'subversion']),
            ('pycharm', ['pycharm']),
            ('vscode', ['vscode', 'visual studio code']),
            
            # Web technologies
            ('javascript', ['javascript', 'js', 'es6', 'ecmascript']),
            ('typescript', ['typescript', 'ts']),
            ('react', ['react', 'reactjs', 'react.js']),
            ('angular', ['angular', 'angularjs', 'angular.js']),
            ('vue', ['vue', 'vue.js', 'vuejs']),
            ('node', ['node', 'node.js', 'nodejs']),
            ('express', ['express', 'express.js']),
            
            # Other programming languages
            ('java', ['java', 'java programming', 'spring boot', 'spring framework']),
            ('c++', ['c++', 'cpp', 'c plus plus']),
            ('c#', ['c#', 'c sharp', 'csharp']),
            ('go', ['go', 'golang']),
            ('php', ['php', 'laravel', 'symfony']),
            ('ruby', ['ruby', 'rails', 'ruby on rails']),
            
            # Data science and ML
            ('machine learning', ['machine learning', 'ml', 'deep learning', 'neural networks']),
            ('data science', ['data science', 'data scientist', 'data analysis']),
            ('tensorflow', ['tensorflow']),
            ('pytorch', ['pytorch']),
            
            # Security
            ('cybersecurity', ['cybersecurity', 'security', 'penetration testing', 'ethical hacking']),
            ('encryption', ['encryption', 'ssl', 'tls', 'cryptography'])
        ]
        
        # Experience level indicators
        experience_levels = {
            5: ['expert', 'master', 'guru', 'specialist', 'architect', 'certified', 'pcpp', 'senior specialist', 'lead architect'],
            4: ['advanced', 'senior', 'lead', 'principal', 'specialist', 'cloudera certified', 'senior developer', 'team lead'],
            3: ['proficient', 'intermediate', 'skilled', 'competent', 'experienced', 'well-acquainted', 'mid-level', 'full-stack'],
            2: ['familiar', 'working knowledge', 'basic understanding', 'junior', 'entry-level', 'associate'],
            1: ['basic', 'fundamental', 'introductory', 'beginner', 'novice', 'foundation', 'getting started']
        }
        
        # Extract skills mentioned in the CV
        for skill_name, keywords in actual_skills:
            for keyword in keywords:
                if keyword in cv_lower:
                    # Find all occurrences and their contexts
                    start = 0
                    while True:
                        pos = cv_lower.find(keyword, start)
                        if pos == -1:
                            break
                        
                        # Get context around the skill mention
                        context_start = max(0, pos - 100)
                        context_end = min(len(cv_lower), pos + len(keyword) + 100)
                        context = cv_lower[context_start:context_end]
                        
                        # Determine skill level from context
                        level = 2  # Default intermediate
                        
                        # Check for experience indicators
                        for exp_level, indicators in experience_levels.items():
                            if any(indicator in context for indicator in indicators):
                                level = exp_level
                                break
                        
                        # Check for years of experience
                        import re
                        years_match = re.search(r'(\d+)\s*(?:years?|yrs?)', context)
                        if years_match:
                            years = int(years_match.group(1))
                            if years >= 5:
                                level = max(level, 4)
                            elif years >= 3:
                                level = max(level, 3)
                            elif years >= 1:
                                level = max(level, 2)
                        
                        skills_found.append({
                            "name": skill_name.title(),
                            "level": level,
                            "context": context[:200]  # Store context for debugging
                        })
                        
                        start = pos + 1
                        break  # Only take first occurrence for now
        
        # Remove duplicates and keep highest level for each skill
        skill_dict = {}
        for skill in skills_found:
            skill_name = skill["name"].lower()
            if skill_name not in skill_dict or skill["level"] > skill_dict[skill_name]["level"]:
                skill_dict[skill_name] = skill
        
        unique_skills = list(skill_dict.values())
        
        print(f"Content-based extraction found {len(unique_skills)} skills from CV")
        return unique_skills
    
    async def extract_skills_from_cv(self, cv_content: str, session: Session) -> List[Dict[str, Any]]:
        """Extract skills and their levels from CV content using Ollama AI only (100% AI, no pattern-based fallback)."""
        if not cv_content or len(cv_content.strip()) < 50:
            print("[Skills] CV content too short or empty (< 50 chars), skipping extraction")
            return []

        print(f"[Skills] Processing CV: {len(cv_content)} chars, model={self.model}, url={self.base_url}")
        ollama_skills = await self._extract_skills_with_ollama(cv_content)

        if ollama_skills and ollama_skills != "FALLBACK_MODE":
            print(f"Ollama AI extracted {len(ollama_skills)} skills")
            return ollama_skills

        # Ollama unavailable or failed: return empty list (no pattern-based fallback)
        print("Ollama AI unavailable or failed; no skills extracted (system is 100% AI-dependent).")
        return []

    async def sync_employee_skills(self, employee_id: int, cv_text: str, session: Session):
        """Extract skills from CV and store them in employee_skills table."""
        extracted_skills = await self.extract_skills_from_cv(cv_text, session)
        
        if not extracted_skills:
            return
            
        # Clear existing skills for this employee
        from app.models.employee import EmployeeSkill
        existing_skills = session.exec(select(EmployeeSkill).where(EmployeeSkill.employee_id == employee_id)).all()
        for skill in existing_skills:
            session.delete(skill)
        
        # Create new EmployeeSkill records
        for skill_data in extracted_skills:
            skill_name = skill_data['name'].strip()
            skill_level = skill_data.get('level', 1)
            
            employee_skill = EmployeeSkill(
                employee_id=employee_id,
                skill_name=skill_name,
                proficiency_level=skill_level
            )
            session.add(employee_skill)
        
        session.commit()

    async def determine_job_from_cv(self, cv_text: str, session: Session) -> Optional[int]:
        """Use AI to determine the best matching job for an employee based on their CV."""
        from app.models.job import Job
        
        jobs = session.exec(select(Job)).all()
        if not jobs:
            print("[AI Job] No jobs in database, cannot assign job")
            return None
        
        # Build jobs list for the prompt
        jobs_list = "\n".join([
            f"ID: {job.id} | Title: {job.title} | Description: {job.description or 'N/A'} | Department: {job.department or 'N/A'}"
            for job in jobs
        ])
        
        prompt = f"""You are an HR assistant. Based on the CV below, determine which job from the list is the BEST match for this person.

CV Content:
{cv_text[:3000]}

Available Jobs:
{jobs_list}

IMPORTANT: Reply with ONLY a JSON object in this exact format:
{{"job_id": <number>, "reason": "<short reason>"}}

If no job is a good match, reply with:
{{"job_id": null, "reason": "No suitable match found"}}

Reply with ONLY the JSON object, nothing else."""

        try:
            response = await self._call_ollama(prompt)
            
            if response == "FALLBACK_MODE":
                print("[AI Job] Ollama unavailable, using fallback matching")
                return self._fallback_job_match(cv_text, jobs)
            
            # Parse JSON response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group(0))
                job_id = result.get("job_id")
                reason = result.get("reason", "")
                
                if job_id is not None:
                    # Validate that the job_id exists
                    valid_ids = {job.id for job in jobs}
                    if job_id in valid_ids:
                        print(f"[AI Job] Assigned job_id={job_id}, reason: {reason}")
                        return job_id
                    else:
                        print(f"[AI Job] AI returned invalid job_id={job_id}, not in {valid_ids}")
                        return self._fallback_job_match(cv_text, jobs)
                else:
                    print(f"[AI Job] AI found no match: {reason}")
                    return self._fallback_job_match(cv_text, jobs)
            else:
                print(f"[AI Job] Could not parse AI response: {response[:200]}")
                return self._fallback_job_match(cv_text, jobs)
                
        except Exception as e:
            print(f"[AI Job] Error: {e}")
            return self._fallback_job_match(cv_text, jobs)
    
    def _fallback_job_match(self, cv_text: str, jobs) -> Optional[int]:
        """Simple keyword-based fallback for job matching when AI is unavailable."""
        cv_lower = cv_text.lower()
        best_job_id = None
        best_score = 0
        
        for job in jobs:
            score = 0
            # Check job title words in CV
            title_words = [w.lower() for w in job.title.split() if len(w) > 2]
            for word in title_words:
                if word in cv_lower:
                    score += 3
            
            # Check job description words in CV
            if job.description:
                desc_words = [w.lower() for w in job.description.split() if len(w) > 3]
                for word in desc_words:
                    if word in cv_lower:
                        score += 1
            
            if score > best_score:
                best_score = score
                best_job_id = job.id
        
        if best_score >= 3:
            print(f"[AI Job Fallback] Matched job_id={best_job_id} with score={best_score}")
            return best_job_id
        
        print("[AI Job Fallback] No suitable match found")
        return None

    def _get_employee_skills_dict(self, employee: Employee, session: Session) -> Dict[str, int]:
        """Get employee skills as a dictionary of skill names to levels."""
        if not employee.skills:
            return {}
        
        # Return skills from employee_skills table
        skills_dict = {}
        for skill in employee.skills:
            skills_dict[skill.skill_name] = skill.proficiency_level
        return skills_dict
    
    def _get_training_skills(self, training: Training) -> Dict[str, int]:
        # Return skill names instead of IDs to match employee CV skills
        skills_dict = {}
        for ts in training.training_skills:
            # Get the skill name from the skill object
            if ts.skill:
                skills_dict[ts.skill.name] = ts.skill_level_gain
            else:
                # Fallback to using the skill_id as string if skill object not available
                skills_dict[str(ts.skill_id)] = ts.skill_level_gain
        return skills_dict
    
    def _calculate_semantic_similarity(self, skill1_name: str, skill2_name: str) -> float:
        """Calculate semantic similarity between two skill names."""
        # Convert to lowercase and remove extra spaces
        s1 = skill1_name.lower().strip()
        s2 = skill2_name.lower().strip()
        
        # Exact match
        if s1 == s2:
            return 1.0
        
        # Check for partial matches
        if s1 in s2 or s2 in s1:
            return 0.8
        
        # Split into words and check overlap
        words1 = set(s1.split())
        words2 = set(s2.split())
        
        if words1 and words2:
            intersection = len(words1.intersection(words2))
            union = len(words1.union(words2))
            if union > 0:
                jaccard_similarity = intersection / union
                # Boost similarity for related technical terms
                if self._are_related_skills(s1, s2):
                    jaccard_similarity = min(jaccard_similarity + 0.3, 1.0)
                return jaccard_similarity
        
        return 0.0
    
    def _are_related_skills(self, skill1: str, skill2: str) -> bool:
        """Check if two skills are related based on common technical terms."""
        related_groups = [
            ['python', 'django', 'flask', 'fastapi', 'programming'],
            ['javascript', 'react', 'vue', 'angular', 'nodejs', 'frontend'],
            ['sql', 'database', 'postgresql', 'mysql', 'mongodb'],
            ['machine learning', 'ai', 'artificial intelligence', 'neural networks'],
            ['data analysis', 'data science', 'statistics', 'pandas'],
            ['cloud', 'aws', 'azure', 'gcp', 'docker', 'kubernetes'],
            ['design', 'ui', 'ux', 'graphic design', 'figma'],
            ['marketing', 'digital marketing', 'seo', 'social media'],
            ['finance', 'accounting', 'financial analysis', 'budgeting'],
            ['management', 'leadership', 'project management', 'team lead']
        ]
        
        s1, s2 = skill1.lower(), skill2.lower()
        
        for group in related_groups:
            group_skills = [skill.lower() for skill in group]
            if any(term in s1 for term in group_skills) and any(term in s2 for term in group_skills):
                return True
        
        return False
    
    async def analyze_skill_gaps(self, employee: Employee, session: Session) -> Dict[str, Any]:
        """Analyze gaps based on actual CV skills vs training course skills using precise semantic matching."""
        # Get employee skills from CV
        employee_skills_dict = self._get_employee_skills_dict(employee, session)
        employee_skill_names = {}
        
        # Get skill names for employee skills directly from CV
        if employee.skills:
            for skill in employee.skills:
                employee_skill_names[skill.skill_name] = skill.proficiency_level  # Store name -> level mapping
        
        # Get all active trainings
        trainings = session.exec(select(Training).where(Training.is_active == True)).all()
        
        recommendations = []
        gaps_aggregate = []  # list of { skill_name, current_level, required_level, gap } for response
        
        for training in trainings:
            training_skills = self._get_training_skills(training)
            # Since training_skills now returns skill names directly, no need to fetch skill objects
            # training_skill_names = {}
            # 
            # # Get training skill names
            # for ts in training.training_skills:
            #     skill_obj = session.get(Skill, ts.skill_id)
            #     if skill_obj:
            #         training_skill_names[ts.skill_id] = skill_obj.name
            
            relevance_score = 0
            matched_skills = []
            missing_skills = []
            improvable_skills = []
            
            # Compare each training skill with employee CV skills
            # training_skills now contains skill names as keys instead of IDs
            for train_skill_name, required_gain in training_skills.items():
                
                best_match_score = 0
                best_match_name = None
                current_level = 0
                
                # Compare with all employee CV skills
                for emp_skill_name, emp_level in employee_skill_names.items():
                    # Calculate semantic similarity
                    similarity = self._calculate_semantic_similarity(train_skill_name, emp_skill_name)
                    
                    if similarity > best_match_score:
                        best_match_score = similarity
                        best_match_name = emp_skill_name
                        current_level = emp_level
                
                # Evaluate the match
                if best_match_score >= 0.8:  # Strong match
                    if current_level < 5:  # Can still improve
                        improvement_needed = min(required_gain, 5 - current_level)
                        if improvement_needed > 0:
                            improvable_skills.append({
                                'training_skill': train_skill_name,
                                'employee_skill': best_match_name,
                                'similarity': best_match_score,
                                'current_level': current_level,
                                'potential_gain': improvement_needed
                            })
                            relevance_score += improvement_needed * best_match_score * 2  # High weight for improvable skills
                    else:
                        # Already expert level
                        matched_skills.append({
                            'training_skill': train_skill_name,
                            'employee_skill': best_match_name,
                            'similarity': best_match_score,
                            'current_level': current_level,
                            'status': 'expert'
                        })
                elif best_match_score >= 0.5:  # Moderate match
                    if current_level < 4:  # Worth learning/Improving
                        missing_skills.append({
                            'training_skill': train_skill_name,
                            'employee_skill': best_match_name or 'None',
                            'similarity': best_match_score,
                            'current_level': current_level,
                            'potential_gain': required_gain
                        })
                        relevance_score += required_gain * best_match_score
                    else:
                        matched_skills.append({
                            'training_skill': train_skill_name,
                            'employee_skill': best_match_name,
                            'similarity': best_match_score,
                            'current_level': current_level,
                            'status': 'related'
                        })
                else:  # No match - completely new skill
                    missing_skills.append({
                        'training_skill': train_skill_name,
                        'employee_skill': 'None',
                        'similarity': 0,
                        'current_level': 0,
                        'potential_gain': required_gain
                    })
                    relevance_score += required_gain * 1.5  # High value for new skills
            
            # Only recommend trainings that strengthen existing skills (where employee already has the skill)
            if improvable_skills:
                # Build addresses list only from improvable skills (current exists and can be improved)
                addresses = [
                    f"{s['training_skill']} (improve from {s['current_level']} to {min(5, s['current_level'] + s['potential_gain'])})"
                    for s in improvable_skills
                ]
                recommendations.append({
                    "training_id": training.id,
                    "training_title": training.title,
                    "addresses_skills": addresses,
                    "matched_skills": matched_skills,
                    "improvable_skills": improvable_skills,
                    "missing_skills": missing_skills,
                    "relevance_score": round(relevance_score, 2),
                    "start_date": str(training.start_date),
                    "end_date": str(training.end_date)
                })
                for s in improvable_skills:
                    req_level = min(s["current_level"] + s["potential_gain"], 5)
                    gaps_aggregate.append({
                        "skill_name": s["training_skill"],
                        "current_level": s["current_level"],
                        "required_level": req_level,
                        "gap": s["potential_gain"]
                    })
                for s in missing_skills:
                    req_level = min(s["current_level"] + s["potential_gain"], 5) if s["current_level"] else min(s["potential_gain"], 5)
                    gaps_aggregate.append({
                        "skill_name": s["training_skill"],
                        "current_level": s["current_level"],
                        "required_level": req_level,
                        "gap": s["potential_gain"]
                    })
        
        # Deduplicate gaps by skill_name (keep max gap per skill)
        gaps_by_skill: Dict[str, Dict[str, Any]] = {}
        for g in gaps_aggregate:
            name = g["skill_name"]
            if name not in gaps_by_skill or g["gap"] > gaps_by_skill[name]["gap"]:
                gaps_by_skill[name] = g
        gaps_list = list(gaps_by_skill.values())
        total_gap_score = sum(g["gap"] for g in gaps_list)
        
        # Sort recommendations by relevance score (descending)
        recommendations.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        return {
            "has_job": employee.job_id is not None,
            "job_title": employee.job.title if employee.job else "N/A",
            "employee_skills_count": len(employee_skill_names),
            "cv_skills": list(employee_skill_names.keys()),
            "gaps": gaps_list,
            "total_gap_score": round(total_gap_score, 2),
            "recommendations": recommendations[:5]
        }

    async def evaluate_eligibility(self, employee: Employee, training: Training, session: Session) -> Dict[str, Any]:
        """Evaluate if an employee is eligible for a training based on precise CV skill matching."""
        # Get employee skills directly from CV
        employee_skill_names = {}
        if employee.skills:
            for skill in employee.skills:
                employee_skill_names[skill.skill_name] = skill.proficiency_level
        
        # Get training skills with names
        training_skills = self._get_training_skills(training)
        training_skill_names = {}
        for ts in training.training_skills:
            skill_obj = session.get(Skill, ts.skill_id)
            if skill_obj:
                training_skill_names[ts.skill_id] = skill_obj.name
        
        # If no skills required for training, make employee eligible
        if not training_skills:
            return {
                "status": "eligible",
                "reason": "No specific skills required for this training",
                "score": 0.9,
                "match_details": [],
                "cv_skills_matched": 0,
                "total_training_skills": 0
            }
        
        # Calculate precise eligibility using semantic similarity
        total_required_skills = len(training_skills)
        exact_matches = 0
        strong_matches = 0
        moderate_matches = 0
        no_matches = 0
        total_skill_gap = 0
        match_details = []
        cumulative_similarity = 0
        
        # training_skills now contains skill names as keys instead of IDs
        for train_skill_name, required_level in training_skills.items():
            
            best_match_score = 0
            best_match_name = None
            best_current_level = 0
            
            # Find the best matching employee CV skill
            for emp_skill_name, emp_level in employee_skill_names.items():
                similarity = self._calculate_semantic_similarity(train_skill_name, emp_skill_name)
                
                if similarity > best_match_score:
                    best_match_score = similarity
                    best_match_name = emp_skill_name
                    best_current_level = emp_level
            
            # Evaluate match quality with stricter criteria
            if best_match_score >= 0.9:  # Exact/Very strong match
                if best_current_level >= required_level:
                    exact_matches += 1
                    match_status = "exact_match"
                    skill_score = 1.0
                else:
                    strong_matches += 1
                    match_status = "strong_partial"
                    skill_score = 0.8
                    total_skill_gap += (required_level - best_current_level)
            elif best_match_score >= 0.7:  # Strong match
                if best_current_level >= required_level:
                    strong_matches += 1
                    match_status = "strong_match"
                    skill_score = 0.9
                else:
                    moderate_matches += 1
                    match_status = "moderate_partial"
                    skill_score = 0.6
                    total_skill_gap += (required_level - best_current_level)
            elif best_match_score >= 0.5:  # Moderate match
                if best_current_level >= required_level:
                    moderate_matches += 1
                    match_status = "moderate_match"
                    skill_score = 0.7
                else:
                    match_status = "weak_partial"
                    skill_score = 0.4
                    total_skill_gap += (required_level - best_current_level)
            else:  # No good match
                match_status = "no_match"
                skill_score = 0.1
                no_matches += 1
                total_skill_gap += required_level
                best_match_name = "None"
                best_current_level = 0
            
            # Add to match details
            match_details.append({
                "training_skill": train_skill_name,
                "employee_skill": best_match_name,
                "similarity": round(best_match_score, 3),
                "required_level": required_level,
                "current_level": best_current_level,
                "match_status": match_status,
                "skill_score": round(skill_score, 3)
            })
            
            cumulative_similarity += best_match_score
        
        # Calculate overall metrics
        total_matched = exact_matches + strong_matches + moderate_matches
        match_percentage = total_matched / total_required_skills if total_required_skills > 0 else 1.0
        average_similarity = cumulative_similarity / total_required_skills if total_required_skills > 0 else 0.0
        
        # Determine eligibility with stricter criteria
        if exact_matches >= total_required_skills * 0.8 and average_similarity >= 0.85:
            # High eligibility - employee has most required skills at sufficient levels
            status = "eligible"
            reason = f"High match: {exact_matches} exact matches, {strong_matches} strong matches out of {total_required_skills} skills"
            score = min(0.9 + (average_similarity * 0.1), 1.0)
        elif match_percentage >= 0.7 and average_similarity >= 0.6:
            # Moderate eligibility
            status = "eligible"
            reason = f"Good match: {exact_matches} exact, {strong_matches} strong, {moderate_matches} moderate matches out of {total_required_skills} skills"
            score = 0.7 + (average_similarity * 0.2)
        elif match_percentage >= 0.5 and average_similarity >= 0.4:
            # Conditional eligibility - may need additional preparation
            status = "conditionally_eligible"
            reason = f"Moderate match with gaps: {no_matches} skills missing, average similarity {average_similarity:.2f}"
            score = 0.5 + (average_similarity * 0.2)
        else:
            # Not eligible
            status = "not_eligible"
            reason = f"Low match: {no_matches} skills missing, only {total_matched} out of {total_required_skills} skills matched"
            score = max(average_similarity * 0.5, 0.1)
        
        return {
            "status": status,
            "reason": reason,
            "score": round(score, 3),
            "match_percentage": round(match_percentage, 3),
            "average_similarity": round(average_similarity, 3),
            "exact_matches": exact_matches,
            "strong_matches": strong_matches,
            "moderate_matches": moderate_matches,
            "no_matches": no_matches,
            "total_required_skills": total_required_skills,
            "skill_gap": total_skill_gap,
            "cv_skills_count": len(employee_skill_names),
            "match_details": match_details
        }
    
    def _build_skill_required_from_trainings(self, session: Session) -> Dict[str, int]:
        """From all active trainings, for each skill name get max required level."""
        trainings = session.exec(select(Training).where(Training.is_active == True)).all()
        skill_max: Dict[str, int] = {}
        for t in trainings:
            for skill_name, level in self._get_training_skills(t).items():
                skill_max[skill_name] = max(skill_max.get(skill_name, 0), level)
        return skill_max

    async def generate_report(self, employees: List[Employee], session: Session) -> Dict[str, Any]:
        """Generate organization-wide AI analytics: gaps, most common gaps, and optional AI summary."""
        total_emp = len(employees)
        if total_emp == 0:
            return {
                "total_employees": 0,
                "employees_with_gaps": 0,
                "gap_percentage": 0,
                "summary": "No employees in the system yet. Add employees and upload CVs to enable AI skill gap analysis.",
                "most_common_gaps": []
            }

        skill_required = self._build_skill_required_from_trainings(session)
        if not skill_required:
            return {
                "total_employees": total_emp,
                "employees_with_gaps": 0,
                "gap_percentage": 0,
                "summary": f"Organization has {total_emp} employee(s). No training courses with skills are defined yet; add skills to trainings to see AI gap analysis.",
                "most_common_gaps": []
            }

        employees_lacking_per_skill: Dict[str, int] = {name: 0 for name in skill_required}
        employees_with_gaps_count = 0

        for employee in employees:
            employee_skills = self._get_employee_skills_dict(employee, session)
            has_any_gap = False
            for train_skill_name, required_level in skill_required.items():
                best_level = 0
                for emp_skill_name, emp_level in employee_skills.items():
                    sim = self._calculate_semantic_similarity(train_skill_name, emp_skill_name)
                    if sim >= 0.5 and emp_level > best_level:
                        best_level = emp_level
                if best_level < required_level:
                    employees_lacking_per_skill[train_skill_name] += 1
                    has_any_gap = True
            if has_any_gap:
                employees_with_gaps_count += 1

        gap_pct = round(100 * employees_with_gaps_count / total_emp, 1) if total_emp else 0
        most_common = [
            {"skill_name": name, "employees_lacking": count, "skill_id": 0}
            for name, count in sorted(
                employees_lacking_per_skill.items(),
                key=lambda x: -x[1]
            ) if count > 0
        ][:15]
        for item in most_common:
            skill_row = session.exec(select(Skill).where(Skill.name == item["skill_name"])).first()
            if skill_row:
                item["skill_id"] = skill_row.id

        summary = (
            f"The organization has {total_emp} employee(s). "
            f"{employees_with_gaps_count} have at least one skill gap ({gap_pct}%). "
        )
        if most_common:
            top_names = ", ".join(g["skill_name"] for g in most_common[:5])
            summary += f"Most common gaps: {top_names}."
        else:
            summary += "No skill gaps identified against current training requirements."

        summary_ai = await self._generate_report_summary_ai(
            total_emp, employees_with_gaps_count, gap_pct, most_common
        )
        if summary_ai:
            summary = summary_ai

        return {
            "total_employees": total_emp,
            "employees_with_gaps": employees_with_gaps_count,
            "gap_percentage": gap_pct,
            "summary": summary,
            "most_common_gaps": most_common
        }

    async def extract_cv_structured(self, cv_content: str) -> Dict[str, Any]:
        """
        HR Data Extraction Engine: parse CV text into structured JSON per schema.
        Returns: full_name, contact (email, phone), hard_skills, soft_skills,
                 tools_and_tech, total_years_experience.
        Missing fields are set to null; skills keep original language (Arabic/English).
        """
        # Clean PDF/parsing artifacts
        cleaned = re.sub(r"\s+", " ", cv_content.strip())
        if len(cleaned) < 20:
            return self._empty_cv_extraction()

        prompt = f"""### ROLE:
Act as a professional HR Data Extraction Engine. Your goal is to parse the provided CV text and convert it into a structured, clean JSON format for database integration.

### TASK:
Analyze the CV text and extract the following information:
1. Candidate Name (Full name).
2. Contact Info (Email and Phone).
3. Hard Skills (Technical skills, programming, certifications).
4. Soft Skills (Communication, leadership, etc.).
5. Tools & Technologies (Software or hardware used).
6. Years of Experience (A single number representing the total years).

### STRICT RULES:
- Output MUST be in valid JSON format ONLY.
- Do NOT include any introductory or concluding text (No "Here is your JSON...").
- If a piece of information is missing, set its value to null.
- Maintain the original language of the skills (if the CV is in Arabic, extract them in Arabic; if English, keep them in English).
- Clean up any PDF parsing artifacts (like strange spaces or symbols).

### JSON SCHEMA:
{{
  "full_name": "string or null",
  "contact": {{
    "email": "string or null",
    "phone": "string or null"
  }},
  "hard_skills": ["list of strings"],
  "soft_skills": ["list of strings"],
  "tools_and_tech": ["list of strings"],
  "total_years_experience": integer or null
}}

### CV TEXT TO ANALYZE:
"""
        prompt += f'"""\n{cleaned[:6000]}\n"""'

        try:
            response = await self._call_ollama(prompt)
            if response == "FALLBACK_MODE":
                return self._empty_cv_extraction()

            # Extract JSON object from response
            json_match = re.search(r"\{[\s\S]*\}", response)
            if not json_match:
                return self._empty_cv_extraction()

            data = json.loads(json_match.group(0))
            return self._normalize_cv_extraction(data)
        except (json.JSONDecodeError, Exception) as e:
            print(f"[CV Extract] Error: {type(e).__name__}: {e}")
            return self._empty_cv_extraction()

    def _empty_cv_extraction(self) -> Dict[str, Any]:
        return {
            "full_name": None,
            "contact": {"email": None, "phone": None},
            "hard_skills": [],
            "soft_skills": [],
            "tools_and_tech": [],
            "total_years_experience": None,
        }

    def _normalize_cv_extraction(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Ensure response matches schema: null for missing, lists for arrays, int or null for years."""
        full_name = data.get("full_name")
        if full_name is not None and not isinstance(full_name, str):
            full_name = str(full_name).strip() or None
        elif isinstance(full_name, str):
            full_name = full_name.strip() or None

        contact = data.get("contact")
        if not isinstance(contact, dict):
            contact = {}
        email = contact.get("email")
        phone = contact.get("phone")
        if email is not None and not isinstance(email, str):
            email = str(email).strip() or None
        elif isinstance(email, str):
            email = email.strip() or None
        if phone is not None and not isinstance(phone, str):
            phone = str(phone).strip() or None
        elif isinstance(phone, str):
            phone = phone.strip() or None

        def to_list(val: Any) -> List[str]:
            if val is None:
                return []
            if isinstance(val, list):
                return [str(x).strip() for x in val if str(x).strip()]
            return [str(val).strip()] if str(val).strip() else []

        hard_skills = to_list(data.get("hard_skills"))
        soft_skills = to_list(data.get("soft_skills"))
        tools_and_tech = to_list(data.get("tools_and_tech"))

        years = data.get("total_years_experience")
        if years is not None:
            try:
                years = int(years)
                if years < 0:
                    years = None
            except (TypeError, ValueError):
                years = None

        return {
            "full_name": full_name,
            "contact": {"email": email, "phone": phone},
            "hard_skills": hard_skills,
            "soft_skills": soft_skills,
            "tools_and_tech": tools_and_tech,
            "total_years_experience": years,
        }

    async def _generate_report_summary_ai(
        self,
        total_employees: int,
        employees_with_gaps: int,
        gap_percentage: float,
        most_common_gaps: List[Dict[str, Any]]
    ) -> Optional[str]:
        """Use Ollama to generate a short AI summary for the organization report."""
        if not most_common_gaps:
            return None
        top_5 = [g["skill_name"] for g in most_common_gaps[:5]]
        prompt = f"""You are an HR analytics assistant. In one short paragraph (2-3 sentences), summarize this data in a professional tone:
- Total employees: {total_employees}
- Employees with skill gaps: {employees_with_gaps} ({gap_percentage}%)
- Top skill gaps: {', '.join(top_5)}

Reply with ONLY the summary paragraph, no bullet points."""
        try:
            response = await self._call_ollama(prompt)
            if response and response != "FALLBACK_MODE" and len(response.strip()) > 20:
                return response.strip()
        except Exception:
            pass
        return None
