@description('Azure region for the app and environment.')
param location string = resourceGroup().location

@description('Public container image, preferably pinned to an immutable version or digest.')
param containerImage string

@secure()
@description('Owner password; minimum 14 characters.')
param appPassword string

@secure()
@description('Session signing secret; use at least 32 random characters.')
param appSecret string

@description('Canonical HTTPS app origin; supply the generated app URL on the second deployment after the first deployment creates it.')
param publicOrigin string = ''

@description('Microsoft Entra app registration supporting personal and work/school accounts with delegated Files.ReadWrite.AppFolder and User.Read.')
param onedriveClientId string

@secure()
@description('Bootstrap refresh token obtained by the installer from the separate OneDrive account. Stored as an Azure Container Apps secret.')
param onedriveBootstrapRefreshToken string

@description('Set true only after the installer verifies encrypted OAuth state round-trips to the OneDrive app folder.')
param oauthStatePersistent bool = false

@description('Unique, globally available Container Apps environment name.')
param environmentName string

@description('Unique Container App name.')
param appName string

resource environment 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: environmentName
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'none'
    }
  }
}

resource app 'Microsoft.App/containerApps@2024-03-01' = {
  name: appName
  location: location
  properties: {
    managedEnvironmentId: environment.id
    configuration: {
      activeRevisionsMode: 'Single'
      secrets: [
        {
          name: 'app-password'
          value: appPassword
        }
        {
          name: 'app-secret'
          value: appSecret
        }
        {
          name: 'onedrive-bootstrap-refresh-token'
          value: onedriveBootstrapRefreshToken
        }
      ]
      ingress: {
        external: true
        targetPort: 8080
        transport: 'auto'
        allowInsecure: false
      }
    }
    template: {
      containers: [
        {
          name: 'code-intelligence-studio'
          image: containerImage
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: [
            {
              name: 'PORT'
              value: '8080'
            }
            {
              name: 'COOKIE_SECURE'
              value: '1'
            }
            {
              name: 'CODE_INTELLIGENCE_DATA_DIR'
              value: '/data'
            }
            {
              name: 'CODE_INTELLIGENCE_MEMORY_DB'
              value: '/data/memory.sqlite3'
            }
            {
              name: 'APP_PASSWORD'
              secretRef: 'app-password'
            }
            {
              name: 'APP_SECRET'
              secretRef: 'app-secret'
            }
            {
              name: 'ONEDRIVE_CLIENT_ID'
              value: onedriveClientId
            }
            {
              name: 'ONEDRIVE_BOOTSTRAP_REFRESH_TOKEN'
              secretRef: 'onedrive-bootstrap-refresh-token'
            }
            {
              name: 'CODE_INTELLIGENCE_OAUTH_STATE_PERSISTENT'
              value: string(oauthStatePersistent)
            }
            {
              name: 'PUBLIC_ORIGIN'
              value: publicOrigin
            }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 1
      }
    }
  }
}

output appUrl string = 'https://${app.properties.configuration.ingress.fqdn}'
