import React from 'react';
import { useAnalysis } from './hooks/useAnalysis';
import { Sidebar } from './components/Sidebar';
import { Header } from './components/Header';
import { api } from './services/api';

// Pages
import { Upload } from './pages/Upload';
import { Progress } from './pages/Progress';
import { Dashboard } from './pages/Dashboard';
import { Profiling } from './pages/Profiling';
import { Classification } from './pages/Classification';
import { SchemaMapping } from './pages/SchemaMapping';
import { MigrationGate } from './pages/MigrationGate';
import { Preview } from './pages/Preview';
import { Reports } from './pages/Reports';

export const App: React.FC = () => {
  const {
    activeTab,
    setActiveTab,
    uploadData,
    selectedSheet,
    setSelectedSheet,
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
  } = useAnalysis();

  const datasetName = uploadData ? uploadData.filename : null;
  const hasJob = !!profiling;
  const changesCount = preview ? preview.changes_log.length : 0;
  
  // Columns for spreadsheet preview
  const columnsList = profiling ? profiling.column_profiles.map(c => c.column) : [];

  const renderContent = () => {
    switch (activeTab) {
      case 'upload':
        return (
          <Upload
            onUpload={handleUpload}
            uploadData={uploadData}
            onRemove={handleReset}
            onRunAnalysis={handleRunAnalysis}
            isUploading={isUploading}
            selectedSheet={selectedSheet}
            setSelectedSheet={setSelectedSheet}
          />
        );
      case 'progress':
        return <Progress jobStatus={jobStatus} />;
      case 'dashboard':
        return (
          <Dashboard
            profiling={profiling}
            classifications={classifications}
            suggestions={suggestions}
            setActiveTab={setActiveTab}
            changesCount={changesCount}
          />
        );
      case 'profiling':
        return (
          <Profiling 
            profiling={profiling} 
            onNavigate={setActiveTab} 
            hasAppliedCleansing={changesCount > 0} 
          />
        );
      case 'cleansing':
      case 'classification':
        return (
          <Classification
            classifications={classifications}
            suggestions={suggestions}
            onApplyCleansing={handleApplyCleansing}
            isCleansingLoading={isCleansingLoading}
            hasAppliedCleansing={changesCount > 0}
            onNavigate={setActiveTab}
          />
        );
      case 'schema':
        return (
          <SchemaMapping
            jobId={jobStatus ? jobStatus.job_id : null}
            schemaTemplates={schemaTemplates}
            selectedTargetSchemaId={selectedTargetSchemaId}
            schemaMappings={schemaMappings}
            onSaveMapping={handleSaveSchemaMapping}
            isLoading={isMappingSaving}
            onNavigate={setActiveTab}
          />
        );
      case 'gate':
        return (
          <MigrationGate
            migrationGate={migrationGate}
            jobId={jobStatus ? jobStatus.job_id : null}
            datasetName={datasetName}
            getDownloadCsvUrl={api.getDownloadCsvUrl}
            getDownloadExcelUrl={api.getDownloadExcelUrl}
            getDownloadReportUrl={api.getDownloadReportUrl}
            suggestions={suggestions}
            onApplyCleansing={handleApplyCleansing}
            isCleansingLoading={isCleansingLoading}
            hasAppliedCleansing={changesCount > 0}
            onNavigate={setActiveTab}
          />
        );
      case 'preview':
        return <Preview preview={preview} columns={columnsList} />;
      case 'reports':
        return (
          <Reports
            jobId={jobStatus ? jobStatus.job_id : null}
            datasetName={datasetName}
            changesCount={changesCount}
          />
        );
      default:
        return (
          <Upload
            onUpload={handleUpload}
            uploadData={uploadData}
            onRemove={handleReset}
            onRunAnalysis={handleRunAnalysis}
            isUploading={isUploading}
            selectedSheet={selectedSheet}
            setSelectedSheet={setSelectedSheet}
          />
        );
    }
  };

  return (
    <div className="flex bg-slate-50 min-h-screen">
      {/* Side panel */}
      <Sidebar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        datasetName={datasetName}
        hasJob={hasJob}
        onReset={handleReset}
      />

      {/* Main screen area */}
      <div className="flex-1 flex flex-col min-w-0">
        <Header datasetName={datasetName} jobStatus={jobStatus} />
        
        <main className="flex-1 overflow-y-auto">
          {renderContent()}
        </main>
      </div>
    </div>
  );
};

export default App;
