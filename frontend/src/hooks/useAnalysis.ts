import { useState, useEffect } from 'react';
import { api } from '../services/api';
import type { 
  UploadResponse, 
  JobStatus, 
  ProfilingResults, 
  SemanticMapping, 
  CleansingSuggestion, 
  DatasetPreviewResponse,
  TargetSchemaTemplate,
  SchemaMappingItem,
  MigrationGateResponse
} from '../types';

export const useAnalysis = () => {
  const [activeTab, setActiveTab] = useState<string>('dashboard');
  const [uploadData, setUploadData] = useState<UploadResponse | null>(null);
  const [selectedSheet, setSelectedSheet] = useState<string>('');
  
  const [jobId, setJobId] = useState<string | null>(null);
  const [jobStatus, setJobStatus] = useState<JobStatus | null>(null);
  
  // Results
  const [profiling, setProfiling] = useState<ProfilingResults | null>(null);
  const [classifications, setClassifications] = useState<SemanticMapping[] | null>(null);
  const [suggestions, setSuggestions] = useState<CleansingSuggestion[] | null>(null);
  const [preview, setPreview] = useState<DatasetPreviewResponse | null>(null);
  
  // Stage 3 & 4 Results
  const [schemaTemplates, setSchemaTemplates] = useState<TargetSchemaTemplate[]>([]);
  const [selectedTargetSchemaId, setSelectedTargetSchemaId] = useState<string>('native');

  const [schemaMappings, setSchemaMappings] = useState<SchemaMappingItem[]>([]);
  const [migrationGate, setMigrationGate] = useState<MigrationGateResponse | null>(null);
  
  // Loading indicators
  const [isUploading, setIsUploading] = useState<boolean>(false);
  const [isCleansingLoading, setIsCleansingLoading] = useState<boolean>(false);
  const [isMappingSaving, setIsMappingSaving] = useState<boolean>(false);

  // Load templates on init
  useEffect(() => {
    api.getSchemaTemplates().then(setSchemaTemplates).catch(console.error);
  }, []);

  // Poll status when jobId is set
  useEffect(() => {
    if (!jobId) return;

    let intervalId: any;
    const checkStatus = async () => {
      try {
        const status = await api.getJobStatus(jobId);
        setJobStatus(status);
        
        if (status.status === 'Completed') {
          clearInterval(intervalId);
          // Load all results across 4 stages
          const profData = await api.getProfiling(jobId);
          const classData = await api.getClassification(jobId);
          const suggData = await api.getIssues(jobId);
          const prevData = await api.getPreview(jobId);
          const mapData = await api.getSchemaMapping(jobId);
          const gateData = await api.getMigrationGate(jobId);
          
          setProfiling(profData);
          setClassifications(classData);
          setSuggestions(suggData);
          setPreview(prevData);
          setSelectedTargetSchemaId(mapData.target_schema_id);
          setSchemaMappings(mapData.mappings);
          setMigrationGate(gateData);
          
          // Automatically advance to Stage 1: Data Profiling once analysis completes
          setActiveTab('profiling');
        } else if (status.status === 'Failed') {
          clearInterval(intervalId);
        }
      } catch (err) {
        console.error('Status check error:', err);
      }
    };

    checkStatus();
    intervalId = setInterval(checkStatus, 2000);
    return () => clearInterval(intervalId);
  }, [jobId]);

  const handleUpload = async (file: File) => {
    setIsUploading(true);
    try {
      const data = await api.uploadFile(file);
      setUploadData(data);
      if (data.available_sheets && data.available_sheets.length > 0) {
        setSelectedSheet(data.available_sheets[0]);
      }
      setJobId(null);
      setJobStatus(null);
      setProfiling(null);
      setClassifications(null);
      setSuggestions(null);
      setPreview(null);
      setSchemaMappings([]);
      setMigrationGate(null);
    } catch (err) {
      console.error('Upload failed:', err);
      alert('Upload failed. Please verify if file is valid CSV or Excel.');
    } finally {
      setIsUploading(false);
    }
  };

  const handleRunAnalysis = async () => {
    if (!uploadData) return;
    try {
      setProfiling(null);
      setClassifications(null);
      setSuggestions(null);
      setPreview(null);
      setSchemaMappings([]);
      setMigrationGate(null);
      
      const res = await api.startAnalysis(uploadData.filepath, selectedSheet || undefined);
      setJobId(res.job_id);
      setJobStatus({
        job_id: res.job_id,
        status: 'Pending',
        progress_stage1: 0,
        progress_stage2: 0,
        progress_stage3: 0,
        progress_stage4: 0,
        created_at: Date.now() / 1000
      });
      setActiveTab('progress');
    } catch (err) {
      console.error('Analysis start failed:', err);
      alert('Failed to launch analysis.');
    }
  };

  const handleApplyCleansing = async (approvedIds: string[], rejectedIds: string[]) => {
    if (!jobId) return;
    setIsCleansingLoading(true);
    try {
      await api.applyCleansing(jobId, approvedIds, rejectedIds);
      const profData = await api.getProfiling(jobId);
      const prevData = await api.getPreview(jobId);
      const gateData = await api.getMigrationGate(jobId);
      setProfiling(profData);
      setPreview(prevData);
      setMigrationGate(gateData);

      
      if (suggestions) {
        setSuggestions(prev => 
          prev ? prev.map(s => ({
            ...s,
            approved: approvedIds.includes(s.issue_id)
          })) : null
        );
      }

      // Automatically switch to Stage 3: Target Schema Mapping once Stage 2 is complete
      setTimeout(() => {
        setActiveTab('schema');
      }, 900);
    } catch (err) {
      console.error('Failed to apply cleaning:', err);
      alert('Error applying cleaning changes.');
    } finally {
      setIsCleansingLoading(false);
    }
  };

  const handleSaveSchemaMapping = async (targetSchemaId: string, updatedMappings: SchemaMappingItem[]) => {
    if (!jobId) return;
    setIsMappingSaving(true);
    try {
      await api.saveSchemaMapping(jobId, targetSchemaId, updatedMappings);
      setSelectedTargetSchemaId(targetSchemaId);
      setSchemaMappings(updatedMappings);
      
      // Reload Stage 4 Gate check
      const gateData = await api.getMigrationGate(jobId);
      setMigrationGate(gateData);

      // Automatically switch to Stage 4: Pre-Migration Gate once Stage 3 is saved
      setTimeout(() => {
        setActiveTab('gate');
      }, 600);
    } catch (err) {
      console.error('Failed to save schema mapping:', err);
      alert('Failed to save schema mapping.');
    } finally {
      setIsMappingSaving(false);
    }
  };

  const handleReset = () => {
    setUploadData(null);
    setSelectedSheet('');
    setJobId(null);
    setJobStatus(null);
    setProfiling(null);
    setClassifications(null);
    setSuggestions(null);
    setPreview(null);
    setSchemaMappings([]);
    setMigrationGate(null);
    setActiveTab('upload');
  };

  return {
    activeTab,
    setActiveTab,
    uploadData,
    selectedSheet,
    setSelectedSheet,
    jobId,
    jobStatus,
    profiling,
    classifications,
    suggestions,
    preview,
    schemaTemplates,
    selectedTargetSchemaId,
    schemaMappings,
    migrationGate,
    isUploading,
    isCleansingLoading,
    isMappingSaving,
    handleUpload,
    handleRunAnalysis,
    handleApplyCleansing,
    handleSaveSchemaMapping,
    handleReset
  };
};
