CREATE TABLE Users(
    Id INT PRIMERY KEY IDENTITY,
    Name NVARCHAR(100),
    Email NVARCHAR(100),
    Password NVARCHAR(200)
);
CREATE TABLE Campaigns (
    Id INT PRIMERY KEY IDENTITY,
    Subject NVARCHAR(200),
    Content NVARCHAR(MAX),
    CreatedAt DATETIME DEFAULT GETDATE(),
);
CREATE TABLE Recipients(
    Id INT PRIMERY KEY IDENTITY,
    CampaignId INT,
    Email NVARCHAR(200), 
    Opened BIT DEFAULT 0,
    Replied BIT DEFAULT 0,
    FollowUpSent BIT DEFAULT 0,
    FOREIGN KEY (CampaignId) REFERANCES Campaigns(Id)
);

CREATE TABLE EmailLogs(
    Id INT PRIMERY KEY IDENTITY,
    RecipientId INT,
    SentTime DATETIME,
    OpenTime DATETIME,
    ReplyTime DATETIME
);